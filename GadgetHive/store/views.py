from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from dashboard.decorators import customers_only, staff_required
from .forms import ProductForm, ReviewForm
from .models import Category, Product, ProductImage, Review, WishlistItem

PAGE_SIZE = 12




def _paginate(request, queryset):
    return Paginator(queryset, PAGE_SIZE).get_page(request.GET.get("page"))


def _search(queryset, query):
    """Shared text search used by the products page and the search page."""
    return queryset.filter(
        Q(name__icontains=query)
        | Q(description__icontains=query)
        | Q(category__name__icontains=query)
        | Q(brand__icontains=query)
    )


def _decimal(value):
    try:
        return Decimal(value) if value else None
    except InvalidOperation:
        return None


def home(request):
    latest_products = Product.objects.filter(is_active=True).select_related("category")[:8]
    categories = Category.objects.filter(is_active=True)
    return render(request, "store/home.html", {"latest_products": latest_products, "categories": categories})


def products(request):
    category_slug = request.GET.get("category")
    sort_by = request.GET.get("sort", "name")
    search_query = request.GET.get("q", "").strip()
    brand = request.GET.get("brand")

    qs = Product.objects.filter(is_active=True).select_related("category")
    if category_slug:
        qs = qs.filter(category__slug=category_slug)
    if search_query:
        qs = _search(qs, search_query)
    min_price, max_price = _decimal(request.GET.get("min_price")), _decimal(request.GET.get("max_price"))
    if min_price is not None:
        qs = qs.filter(price__gte=min_price)
    if max_price is not None:
        qs = qs.filter(price__lte=max_price)
    if request.GET.get("in_stock"):
        qs = qs.filter(stock__gt=0)
    if brand:
        qs = qs.filter(brand__iexact=brand)

    ordering = {"price_low": "price", "price_high": "-price", "newest": "-created_at"}.get(sort_by, "name")
    qs = qs.order_by(ordering)

    brands = (
        Product.objects.filter(is_active=True).exclude(brand__isnull=True).exclude(brand__exact="")
        .values_list("brand", flat=True).distinct().order_by("brand")
    )
    current_category = Category.objects.filter(slug=category_slug).first() if category_slug else None

    return render(request, "store/products.html", {
        "products": _paginate(request, qs),
        "categories": Category.objects.filter(is_active=True),
        "current_category": current_category,
        "sort_by": sort_by,
        "search_query": search_query,
        "category_slug": category_slug,
        "brands": brands,
        "selected_brand": brand,
    })


def category(request, slug):
    cat = get_object_or_404(Category, slug=slug, is_active=True)
    qs = Product.objects.filter(category=cat, is_active=True).select_related("category")
    return render(request, "store/category.html", {"products": _paginate(request, qs), "category": cat})


def search(request):
    query = request.GET.get("q", "").strip()
    if query:
        qs = _search(Product.objects.filter(is_active=True).select_related("category"), query)
    else:
        qs = Product.objects.none()
    return render(request, "store/search.html", {"products": _paginate(request, qs), "query": query})


def product(request, slug):
    product = get_object_or_404(Product.objects.select_related("category"), slug=slug, is_active=True)
    reviews = product.reviews.select_related("user")
    stats = reviews.aggregate(avg=Avg("rating"), count=Count("id"))
    context = {
        "product": product,
        "reviews": reviews,
        "avg_rating": stats["avg"],
        "review_count": stats["count"],
    }
    if request.user.is_authenticated:
        existing = reviews.filter(user=request.user).first()
        context["review_form"] = ReviewForm(instance=existing)
        context["has_reviewed"] = existing is not None
        context["in_wishlist"] = WishlistItem.objects.filter(user=request.user, product=product).exists()
    return render(request, "store/product_detail.html", context)


@login_required
@require_POST
def add_review(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    existing = Review.objects.filter(product=product, user=request.user).first()
    form = ReviewForm(request.POST, instance=existing)
    if form.is_valid():
        review = form.save(commit=False)
        review.product, review.user = product, request.user
        review.save()
        messages.success(request, "Thanks for your review!")
    else:
        messages.error(request, "Please choose a rating between 1 and 5.")
    return redirect("store:product_detail", slug=product.slug)


@login_required
@customers_only
@require_POST
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
    if created:
        messages.success(request, f'"{product.name}" added to your wishlist.')
    else:
        item.delete()
        messages.info(request, f'"{product.name}" removed from your wishlist.')
    next_url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect("store:product_detail", slug=product.slug)


@login_required
@customers_only
def wishlist(request):
    items = WishlistItem.objects.filter(user=request.user, product__is_active=True).select_related("product", "product__category")
    return render(request, "store/wishlist.html", {"items": items})


@staff_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            product.images.filter(pk__in=request.POST.getlist("remove_images")).delete()
            next_pos = (product.images.order_by("-position").values_list("position", flat=True).first() or 0) + 1
            for offset, upload in enumerate(request.FILES.getlist("extra_images")):
                ProductImage.objects.create(product=product, image=upload, position=next_pos + offset)
            messages.success(request, "Product updated.")
            return redirect("dashboard:products")
    else:
        form = ProductForm(instance=product)
    return render(request, "store/product_detail_admin.html", {"form": form, "product": product, "section": "products"})
