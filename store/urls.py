from django.urls import path
from . import views



urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('products/', views.product_list, name='products'),
    path("products/<slug:category_slug>/", views.product_list, name="products_by_category"),
   path("product/<int:product_id>/", views.product_detail, name="product_detail"),
     path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path("newsletter-signup/", views.newsletter_signup, name="newsletter_signup"),
     path('checkout/', views.checkout, name='checkout'),
     path('order-success/', views.order_success, name='order_success'),

]