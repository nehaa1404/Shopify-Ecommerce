from django.urls import path
from . import views

urlpatterns = [

    path("", views.home, name="home"),

    path('products/', views.products, name='products'),

    path('cart/', views.cart, name='cart'),

    path('checkout/', views.checkout, name='checkout'),

    path('contact/', views.contact, name='contact'),

    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),

    path('remove-from-cart/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),

    path('clear-cart/', views.clear_cart, name='clear_cart'),

    path('product/<int:product_id>/', views.product_detail, name='product_detail'),

    path("order-success/", views.order_success, name="order_success"),

    path('buy-now/<int:product_id>/', views.buy_now, name='buy_now'),


    path('wishlist/', views.wishlist, name='wishlist'),

    path(
    'wishlist/add/<int:product_id>/',
    views.add_to_wishlist,
    name='add_to_wishlist'),


    path(
    'wishlist/remove/<int:product_id>/',
    views.remove_from_wishlist,
    name='remove_from_wishlist'),


    path('category/<str:category_name>/', views.category_products, name='category_products'),



    path(
    'cart/update/<int:product_id>/<str:action>/',
    views.update_cart_quantity,
    name='update_cart_quantity'),


]
