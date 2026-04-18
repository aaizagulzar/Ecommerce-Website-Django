from django.shortcuts import render, get_object_or_404,redirect
from django.contrib.auth.decorators import login_required
from .models import Product, Category
from .models import CartItem
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.db.models import Q
from django.db.models import Count
from django.db.models import Sum
from .models import Testimonial
from .forms import NewsletterForm
from django.contrib import messages
from .models import NewsletterSubscriber


def checkout(request):
    cart_items = CartItem.objects.filter(user=request.user)

    # Har item ka total manually calculate karenge
    for item in cart_items:
        item.total = item.product.price * item.quantity  

    total_price = sum(item.total for item in cart_items)

    if request.method == "POST":
        # Yahan tum order save kar sakti ho
        return redirect("store/order_success")

    return render(request, "store/checkout.html", {
        "cart_items": cart_items,
        "total_price": total_price
    })


def order_success(request):
    return render(request, "store/order_success.html")

def newsletter_signup(request):
    if request.method == "POST":
        email = request.POST.get("email")

        if NewsletterSubscriber.objects.filter(email=email).exists():
            messages.warning(request, "You are already subscribed!")
        else:
            NewsletterSubscriber.objects.create(email=email)
            messages.success(request, "Thanks for subscribing!")

        return redirect(request.META.get('HTTP_REFERER', '/'))  # Redirect back

    return redirect("/")

@login_required(login_url='login')
def home(request):
    products = Product.objects.filter(available=True)
    categories = Category.objects.all()
    latest_products = Product.objects.filter(available=True).order_by('-created')[:8]
    testimonials = Testimonial.objects.all().order_by('-created_at')[:5]
    
    popular_categories = Category.objects.annotate(
        product_count=Count('products')
    ).order_by('-product_count')[:4]

    best_selling = Product.objects.annotate(
        total_sold=Sum('cartitem__quantity')
    ).order_by('-total_sold')[:8]

    limited_offer = Product.objects.filter(discount__gt=0).order_by('?').first()
    form = NewsletterForm()
    if request.method == 'POST':
        form = NewsletterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "You have subscribed successfully!")
            return redirect('home')
   
    return render(request, 'home.html', {
       'products': products, 'categories': categories ,'latest_products': latest_products ,'products_by_category': popular_categories,
         'best_selling': best_selling , 'limited_offer': limited_offer,  'testimonials': testimonials, 'newsletter_form': form,

    })

def products(request):
    return render(request, 'products.html')

def about(request):
    return render(request, 'about.html')


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)

    # Query params
    query = request.GET.get('q')
    category_slug_param = request.GET.get('category')
    sort = request.GET.get('sort')
    filter_by = request.GET.get('filter')

    # Filter by category
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    elif category_slug_param:
        category = get_object_or_404(Category, id=category_slug_param)
        products = products.filter(category=category)

    # Search
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(brand__icontains=query)
        )

    # Sidebar filters
    if filter_by == "best":
        products = products.order_by("-reviews_count")[:10]

    elif sort == "newest":
        products = products.order_by("-created")

    elif sort == "low-to-high":
        products = products.order_by("price")

    elif sort == "high-to-low":
        products = products.order_by("-price")

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        html = render(request, "store/includes/product_cards.html", {
            "products": products
        }).content.decode("utf-8")
        return JsonResponse({"html": html})

    context = {
        "category": category,
        "categories": categories,
        "products": products,
    }
    return render(request, "store/product_list.html", context)


def product_detail(request,  product_id):
    product = get_object_or_404(Product,  id=product_id)
    sizes = product.size.split(",") if product.size else [] 
    related_products = Product.objects.filter(
        category=product.category, available=True
    ).exclude(id=product.id)[:4] 
     # Split sizes here
    return render(request, 'store/product_detail.html', {
        'product': product,
        'sizes': sizes,
         'related_products': related_products,
    })

def cart_detail(request):
    cart_items = []

    if request.user.is_authenticated:
        for cart_item in CartItem.objects.filter(user=request.user):
            cart_items.append({
                'id': cart_item.product.id,
                'name': cart_item.product.name,
                'image': cart_item.product.image.url if cart_item.product.image else '',
                'price': float(cart_item.product.price),
                'quantity': cart_item.quantity,
                'total': float(cart_item.product.price) * cart_item.quantity
            })
    else:
        for item in request.session.get('cart', []):
            cart_items.append({
                'id': item['id'],
                'name': item['name'],
                'image': item.get('image', ''),
                'price': float(item['price']),
                'quantity': item['quantity'],
                'total': float(item['price']) * item['quantity']
            })

    total_price = sum(item['total'] for item in cart_items)

    return render(request, 'store/cart_detail.html', {
        'cart_items': cart_items,
        'total_price': total_price
    })


def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if request.user.is_authenticated:
        cart_item, created = CartItem.objects.get_or_create(user=request.user, product=product)
        if not created:
            cart_item.quantity += 1
        cart_item.save()
    else:
        cart = request.session.get('cart', [])
        for item in cart:
            if item['id'] == product.id:
                item['quantity'] += 1
                break
        else:
            cart.append({
                'id': product.id,
                'name': product.name,
                'image': product.image.url if product.image else '',
                'price': str(product.price),
                'quantity': 1
            })
        request.session['cart'] = cart

    return redirect('cart_detail')




def cart_remove(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if request.user.is_authenticated:
        try:
            cart_item = CartItem.objects.get(user=request.user, product=product)
            if cart_item.quantity > 1:
                cart_item.quantity -= 1
                cart_item.save()
            else:
                cart_item.delete()
        except CartItem.DoesNotExist:
            pass
    else:
        cart = request.session.get('cart', [])
        updated_cart = []
        for item in cart:
            if item['id'] == product_id:
                if item['quantity'] > 1:
                    item['quantity'] -= 1
                    updated_cart.append(item)
                # agar quantity 1 thi to wo add hi nahi hoga (delete ho jayega)
            else:
                updated_cart.append(item)
        request.session['cart'] = updated_cart

    return redirect('cart_detail')


