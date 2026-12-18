from urllib.parse import urlsplit

from django.urls import reverse, resolve, Resolver404
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages


def register(request):

    if request.method == 'POST':

        username = request.POST['username'].strip()
        email = request.POST['email'].strip()
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']
        if len(username) > 10:
            messages.error(
                request,
                'Username cannot exceed 10 characters.'
            )
            return redirect('register')


        if password != confirm_password:
            messages.error(request, 'Passwords Do Not Match.')
            return redirect('register')


        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username Already Exists.')
            return redirect('register')


        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'This Email Address is Already Registered.')
            return redirect('register')


        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        messages.success(
            request,
            'Account Created Successfully! Please Login.'
        )

        return redirect('login')

    return render(request, 'accounts/register.html')





def user_login(request):

    if request.method == 'POST':

        login_input = request.POST['username'].strip()
        password = request.POST['password']

        if '@' in login_input:
            user_obj = User.objects.filter(
                email__iexact=login_input
            ).first()

            username = user_obj.username if user_obj else None
        else:
            username = login_input

        user = authenticate(
            request,
            username=username,
            password=password
        ) if username else None

        if user is not None:

            login(request, user)

            messages.success(
                request,
                f'Welcome back, {user.username}! 👋'
            )

            next_url = request.POST.get('next') or request.GET.get('next')

            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            ):

                try:
                    match = resolve(urlsplit(next_url).path)

                    if match.url_name in ['add_to_cart', 'add_to_wishlist']:
                        product_id = match.kwargs.get('product_id')

                        if product_id:
                            return redirect(
                                'product_detail',
                                product_id=product_id
                            )

                except Resolver404:
                    pass

                return redirect(next_url)

            return redirect('home')

        else:
            messages.error(
                request,
                'Invalid username/email or password.'
            )

    return render(request, 'accounts/login.html')

@require_POST
def user_logout(request):

    logout(request)

    messages.success(
        request,
        'You have been logged out successfully.'
    )

    return redirect('home')