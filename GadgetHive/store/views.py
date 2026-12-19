from django.shortcuts import render,get_object_or_404,redirect
from decimal import Decimal
from django.db.models import Q
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Product,Category
from .forms import ProductForm
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test


# Create your views here.

def home(request):
    latest_products = Product.objects.filter(is_active=True).order_by('-created_at')[:8]
    categories = Category.objects.filter(is_active=True)
    
    context = {
        "latest_products": latest_products,
        "categories": categories
    }
    return render(request, "store/home.html", context)

def products(request):
    # Get filter parameters
    category_slug = request.GET.get('category')
    sort_by = request.GET.get('sort', 'name')  
    search_query = request.GET.get('q', '')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    in_stock = request.GET.get('in_stock')
    brand = request.GET.get('brand')
    
    # Base queryset
    products = Product.objects.filter(is_active=True).select_related("category")
    
    # Apply category filter
    if category_slug:
        products = products.filter(category__slug=category_slug)
    
    # Apply search filter
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query) |
            Q(brand__icontains=search_query)
        )
    
    # Apply price range filter
    if min_price and min_price.isdigit():
        products = products.filter(price__gte=Decimal(min_price))
    if max_price and max_price.isdigit():
        products = products.filter(price__lte=Decimal(max_price))
    
    # Apply stock filter
    if in_stock:
        products = products.filter(stock__gt=0)

    # Apply brand filter
    if brand:
        products = products.filter(brand__iexact=brand)
    
    # Apply sorting
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'name':
        products = products.order_by('name')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')
    else:
        products = products.order_by('name')  # Default sort
    
    # Get all categories for filter dropdown
    categories = Category.objects.filter(is_active=True)
    # Get all brands for filter dropdown
    brands = Product.objects.filter(is_active=True).exclude(brand__isnull=True).exclude(brand__exact="").values_list('brand', flat=True).distinct().order_by('brand')
    
    # Get current category for display
    current_category = None
    if category_slug:
        current_category = Category.objects.filter(slug=category_slug).first()
    
    # Pagination
    paginator = Paginator(products, 12)  # Show 12 products per page
    page = request.GET.get('page')
    
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)
    
    context = {
        'products': products,
        'categories': categories,
        'current_category': current_category,
        'sort_by': sort_by,
        'search_query': search_query,
        'category_slug': category_slug,
        'brands': brands,
        'selected_brand': brand,
    }
    
    return render(request, "store/products.html", context)

def category(request,slug):
    cat = get_object_or_404(Category, slug=slug, is_active=True)
    products = Product.objects.filter(category=cat, is_active=True)
    return render(request,"store/category.html",{"products":products,"category":cat})
# In your views.py file

def product(request, slug):
    product = get_object_or_404(Product.objects.select_related("category"), slug=slug, is_active=True)
    return render(request, "store/product_detail.html", {"product": product})


def search(request):
    query = request.GET.get('q', '')
    if query:
        products = Product.objects.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query) |
            Q(category__name__icontains=query),
            is_active=True
        )
    else:
        products = Product.objects.none()
    
    return render(request, "store/search.html", {"products": products})

def staff_required(view_func):
    return user_passes_test(lambda u: u.is_staff)(view_func)

@staff_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Product updated.")
            return redirect("store:product_detail", slug=product.slug)
    else:
        form = ProductForm(instance=product)

    return render(request, "store/product_detail_admin.html", {"form": form, "product": product})