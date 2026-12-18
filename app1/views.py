
from django.shortcuts import render, redirect, get_object_or_404

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from django.db import transaction

from .models import (
    Product,
    Cart,
    CartItem,
    Wishlist,
    WishlistItem,
    Order,
    OrderItem
)





def home(request):

    products = Product.objects.all()[:3]

    return render(request, 'app1/home.html', {
        'products': products
    })


def contact(request):

    return render(request, 'app1/contact.html')




def products(request):

    query = request.GET.get('q', '')

    if query:
        all_products = Product.objects.filter(
            name__icontains=query
        )
    else:
        all_products = Product.objects.all()

    context = {
        'products': all_products,
        'query': query
    }

    return render(request, 'app1/products.html', context)



@login_required
def cart(request):

    user_cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    cart_items = CartItem.objects.filter(
        cart=user_cart
    ).select_related('product')

    total = sum(
        item.product.price * item.quantity
        for item in cart_items
    )

    context = {
        'cart_items': cart_items,
        'total': total,
        'logged_in_cart': True,
    }

    return render(
        request,
        'app1/cart.html',
        context
    )


@login_required
def checkout(request):

    # CLEAR OLD BUY NOW SESSION WHEN CHECKING OUT FROM CART

    if request.GET.get('source') == 'cart':

        request.session.pop(
            'buy_now_product',
            None
        )

    buy_now_product_id = request.session.get(
        'buy_now_product'
    )



    if buy_now_product_id:

        product = get_object_or_404(
            Product,
            id=buy_now_product_id
        )

        checkout_items = [{
            'product': product,
            'quantity': 1
        }]



    else:

        cart, created = Cart.objects.get_or_create(
            user=request.user
        )

        cart_items = CartItem.objects.filter(
            cart=cart
        ).select_related('product')

        checkout_items = [
            {
                'product': item.product,
                'quantity': item.quantity
            }
            for item in cart_items
        ]



    total = sum(
        item['product'].price * item['quantity']
        for item in checkout_items
    )

    if not checkout_items:

        messages.warning(
            request,
            "Your cart is empty."
        )

        return redirect('cart')



    if request.method == "POST":

        payment_method = request.POST.get(
            'payment_method'
        )

        if payment_method not in [
            'cod',
            'upi_demo',
            'card_demo'
        ]:

            messages.error(
                request,
                "Please select a valid payment method."
            )

            return redirect('checkout')

        required_fields = [
            'name',
            'email',
            'phone',
            'address',
            'city',
            'pincode'
        ]

        if not all(
            request.POST.get(field, '').strip()
            for field in required_fields
        ):

            messages.error(
                request,
                "Please fill in all shipping details."
            )

            return redirect('checkout')

        payment_status = (
            'pending'
            if payment_method == 'cod'
            else 'paid'
        )

        with transaction.atomic():

            order = Order.objects.create(

                user=request.user,

                full_name=request.POST.get('name').strip(),

                email=request.POST.get('email').strip(),

                phone=request.POST.get('phone').strip(),

                address=request.POST.get('address').strip(),

                city=request.POST.get('city').strip(),

                pincode=request.POST.get('pincode').strip(),

                total_amount=total,

                payment_method=payment_method,

                payment_status=payment_status
            )



            for item in checkout_items:

                product = item['product']

                OrderItem.objects.create(

                    order=order,

                    product=product,

                    product_name=product.name,

                    unit_price=product.price,

                    quantity=item['quantity']
                )



            if buy_now_product_id:

                request.session.pop(
                    'buy_now_product',
                    None
                )

            else:

                CartItem.objects.filter(
                    cart=cart
                ).delete()



        request.session['last_order_id'] = order.id

        return redirect('order_success')

    context = {

        'cart_items': (
            checkout_items
            if not buy_now_product_id
            else []
        ),

        'buy_now_product': (
            checkout_items[0]['product']
            if buy_now_product_id
            else None
        ),

        'checkout_items': checkout_items,

        'total': total,
    }

    return render(
        request,
        'app1/checkout.html',
        context
    )




@login_required
def order_success(request):

    order_id = request.session.get('last_order_id')

    if not order_id:
        return redirect('products')

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(
        request,
        "app1/order_success.html",
        {'order': order}
    )




@login_required
@require_POST
def add_to_cart(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    user_cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    cart_item, item_created = CartItem.objects.get_or_create(
        cart=user_cart,
        product=product
    )

    if item_created:

        messages.success(
            request,
            f"🛒 {product.name} has been added to your cart!"
        )

    else:

        messages.info(
            request,
            f"{product.name} is already in your cart."
        )

    return redirect(
        request.META.get(
            'HTTP_REFERER',
            'products'
        )
    )



@require_POST
def remove_from_cart(request, product_id):

    if request.user.is_authenticated:

        user_cart = Cart.objects.filter(
            user=request.user
        ).first()

        if user_cart:

            CartItem.objects.filter(
                cart=user_cart,
                product_id=product_id
            ).delete()

        return redirect('cart')

    cart = request.session.get(
        'cart',
        []
    )

    product_id = str(product_id)

    if product_id in cart:

        cart.remove(product_id)

    request.session['cart'] = cart

    return redirect('cart')




@login_required
@require_POST
def update_cart_quantity(request, product_id, action):

    if request.method != "POST":
        return redirect('cart')

    user_cart = Cart.objects.filter(
        user=request.user
    ).first()

    if not user_cart:
        return redirect('cart')

    cart_item = CartItem.objects.filter(
        cart=user_cart,
        product_id=product_id
    ).first()

    if not cart_item:
        return redirect('cart')

    if action == 'increase':
        cart_item.quantity += 1
        cart_item.save(update_fields=['quantity'])

    elif action == 'decrease':
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save(update_fields=['quantity'])

    return redirect('cart')




@require_POST
def clear_cart(request):

    if request.user.is_authenticated:

        user_cart = Cart.objects.filter(
            user=request.user
        ).first()

        if user_cart:

            CartItem.objects.filter(
                cart=user_cart
            ).delete()

        return redirect('cart')

    request.session['cart'] = []

    return redirect('cart')




def product_detail(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    context = {
        'product': product
    }

    return render(
        request,
        'app1/product_detail.html',
        context
    )




@login_required
@require_POST
def buy_now(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    request.session['buy_now_product'] = product.id

    return redirect('checkout')




@login_required
def wishlist(request):

    wishlist, created = Wishlist.objects.get_or_create(
        user=request.user
    )

    wishlist_items = WishlistItem.objects.filter(
        wishlist=wishlist
    ).select_related('product')

    wishlist_products = [
        item.product
        for item in wishlist_items
    ]

    context = {
        'wishlist_products': wishlist_products
    }

    return render(
        request,
        'app1/wishlist.html',
        context
    )




@login_required
@require_POST
def add_to_wishlist(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    wishlist, created = Wishlist.objects.get_or_create(
        user=request.user
    )

    wishlist_item, item_created = WishlistItem.objects.get_or_create(
        wishlist=wishlist,
        product=product
    )

    if item_created:

        messages.success(
            request,
            f"❤️ {product.name} has been added to your wishlist!"
        )

    else:

        messages.info(
            request,
            f"❤️ {product.name} is already in your wishlist."
        )

    return redirect(
        request.META.get(
            'HTTP_REFERER',
            'products'
        )
    )




@login_required
@require_POST
def remove_from_wishlist(request, product_id):

    wishlist = Wishlist.objects.filter(
        user=request.user
    ).first()

    if wishlist:

        WishlistItem.objects.filter(
            wishlist=wishlist,
            product_id=product_id
        ).delete()

    return redirect('wishlist')




def category_products(request, category_name):

    products = Product.objects.filter(
        category=category_name
    )

    return render(
        request,
        'app1/category.html',
        {
            'products': products,
            'category_name': category_name.replace(
                '_',
                ' '
            ).title()
        }
    )
