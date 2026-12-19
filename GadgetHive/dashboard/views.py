from datetime import datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.humanize.templatetags.humanize import intcomma
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.paginator import Paginator
from django.http import HttpResponseBadRequest
from django.db import transaction
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.deletion import ProtectedError
from django.db.models.functions import ExtractWeekDay, TruncDate, TruncMonth, TruncWeek
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from orders.models import Order, OrderItem
from store.forms import ProductForm
from store.models import Category, Product, ProductImage

from .decorators import staff_required

PAGE_SIZE = 15
REVENUE_STATUSES = ("pending", "processing", "completed")  # cancelled orders don't count as sales
LINE_TOTAL = ExpressionWrapper(F("quantity") * F("price"), output_field=DecimalField(max_digits=14, decimal_places=2))


def _page(request, queryset, size=PAGE_SIZE):
    return Paginator(queryset, size).get_page(request.GET.get("page"))


def _querystring(request):
    """Current filters without the page number, for pagination links."""
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()


# --------------------------------------------------------------------------- #
# Overview / sales insights
# --------------------------------------------------------------------------- #
PERIODS = {"7": 7, "30": 30, "90": 90, "365": 365, "all": None}
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
VALUE_BUCKETS = [("Under ₹2,000", 0, 2000), ("₹2,000 – ₹10,000", 2000, 10000), ("₹10,000 – ₹50,000", 10000, 50000),
                 ("₹50,000 – ₹1,00,000", 50000, 100000), ("Over ₹1,00,000", 100000, None)]


def _delta(current, previous):
    """Percent change vs the previous period, or None when there's nothing to compare."""
    if not previous:
        return None
    return round((current - previous) / previous * 100, 1)


def _status_summary(qs):
    """One grouped query: order count and revenue per status for the given orders."""
    by_status = {r["status"]: (r["n"], r["t"] or Decimal("0")) for r in qs.values("status").annotate(n=Count("id"), t=Sum("total"))}
    sales = [by_status.get(code, (0, Decimal("0"))) for code in REVENUE_STATUSES]
    revenue = sum((t for _, t in sales), Decimal("0"))
    n_sales = sum(n for n, _ in sales)
    return {
        "by_status": by_status, "revenue": revenue, "sales": n_sales, "orders": sum(n for n, _ in by_status.values()),
        "aov": (revenue / n_sales) if n_sales else Decimal("0"),
    }


def _money(value):
    return f"₹{intcomma(int(value))}"


def _series(now, days):
    """Revenue/order buckets: daily up to 90 days, weekly for a year, monthly for all time."""
    if days and days <= 90:
        unit, trunc = "day", TruncDate
        first = (now - timedelta(days=days - 1)).date()
    elif days:
        unit, trunc = "week", TruncWeek
        first = (now - timedelta(days=days)).date()
    else:
        unit, trunc = "month", TruncMonth
        oldest = Order.objects.order_by("created_at").values_list("created_at", flat=True).first()
        first = (oldest or now).date()
    rows = (Order.objects.filter(status__in=REVENUE_STATUSES, created_at__date__gte=first)
            .annotate(d=trunc("created_at")).values("d").annotate(t=Sum("total"), n=Count("id")))
    data = {(r["d"].date() if hasattr(r["d"], "date") else r["d"]): (r["t"], r["n"]) for r in rows}
    buckets, today = [], now.date()
    if unit == "month":
        cur = first.replace(day=1)
        while cur <= today.replace(day=1):
            buckets.append(cur)
            cur = (cur.replace(day=28) + timedelta(days=4)).replace(day=1)
    else:
        step = timedelta(days=1 if unit == "day" else 7)
        cur = first - timedelta(days=first.weekday()) if unit == "week" else first
        while cur <= today:
            buckets.append(cur)
            cur += step
    series = []
    for d in buckets:
        total, n = data.get(d, (Decimal("0"), 0))
        label = d.strftime("%b %Y") if unit == "month" else (f"Week of {d:%b %d, %Y}" if unit == "week" else f"{d:%a, %b %d, %Y}")
        series.append({"day": d, "iso": d.isoformat(), "total": total, "orders": n, "label": label, "revenue_text": _money(total)})
    peak = max((p["total"] for p in series), default=Decimal("0")) or Decimal("1")
    for p in series:
        p["pct"] = max(int(p["total"] / peak * 100), 2 if p["total"] else 0)
    # Round the axis maximum to a tidy number and label four gridlines.
    magnitude = 10 ** max(len(str(int(peak))) - 1, 0)
    top = ((int(peak) // magnitude) + 1) * magnitude if peak else 1
    for p in series:
        p["pct"] = max(int(p["total"] / top * 100), 2 if p["total"] else 0)
    ticks = [{"pct": pct, "label": f"₹{_short(top * pct // 100)}"} for pct in (100, 75, 50, 25)]
    return unit, series, ticks


def _short(value):
    """12,50,000 → 12.5L style compact rupee labels."""
    value = int(value)
    if value >= 10_000_000:
        return f"{value / 10_000_000:.1f}Cr".replace(".0", "")
    if value >= 100_000:
        return f"{value / 100_000:.1f}L".replace(".0", "")
    if value >= 1_000:
        return f"{value / 1_000:.0f}K"
    return str(value)


DASHBOARD_CACHE_SECONDS = 120


@staff_required
def home(request):
    period = request.GET.get("period", "365")
    if period not in PERIODS:
        period = "365"
    key = f"dashboard:{period}"
    if request.GET.get("refresh"):
        cache.delete(key)
    context = cache.get(key)
    if context is None:
        context = _build_dashboard(period)
        cache.set(key, context, DASHBOARD_CACHE_SECONDS)
    return render(request, "dashboard/home.html", {**context, "refresh_seconds": DASHBOARD_CACHE_SECONDS})


def _build_dashboard(period):
    """Compute every dashboard number with a handful of grouped queries (no per-row Python work)."""
    days = PERIODS[period]
    now = timezone.now()
    since = now - timedelta(days=days) if days else None

    orders = Order.objects.filter(created_at__gte=since) if since else Order.objects.all()
    sales = orders.filter(status__in=REVENUE_STATUSES)
    items = OrderItem.objects.filter(order__in=sales)

    cur = _status_summary(orders)
    by_status = cur["by_status"]
    cancelled = by_status.get("cancelled", (0, 0))[0]
    completed = by_status.get("completed", (0, 0))[0]
    n_orders = cur["orders"]

    units = items.aggregate(n=Sum("quantity"))["n"] or 0
    users = User.objects.filter(is_staff=False).aggregate(
        total=Count("id"), new=Count("id", filter=Q(date_joined__gte=since)) if since else Count("id"))
    per_buyer = list(sales.values("user").annotate(n=Count("id")).values_list("n", flat=True))
    buyers = len(per_buyer)
    repeat = sum(1 for n in per_buyer if n > 1)

    threshold = settings.LOW_STOCK_THRESHOLD
    active = Product.objects.filter(is_active=True).aggregate(
        total=Count("id"), low=Count("id", filter=Q(stock__lte=threshold)), out=Count("id", filter=Q(stock=0)),
        value=Sum(ExpressionWrapper(F("price") * F("stock"), output_field=DecimalField(max_digits=16, decimal_places=2))))

    stats = {
        "revenue": cur["revenue"], "orders": n_orders, "sales_count": cur["sales"], "avg_order": cur["aov"], "units": units,
        "cancelled": cancelled,
        "cancel_rate": round(cancelled * 100 / n_orders, 1) if n_orders else 0,
        "fulfil_rate": round(completed * 100 / n_orders, 1) if n_orders else 0,
        "customers": users["total"], "new_customers": users["new"],
        "buyers": buyers, "repeat_rate": round(repeat * 100 / buyers, 1) if buyers else 0,
        "units_per_order": round(units / cur["sales"], 2) if cur["sales"] else 0,
        "products": active["total"], "low_stock": active["low"],
    }
    deltas = {}
    if since:
        prev = _status_summary(Order.objects.filter(created_at__gte=since - timedelta(days=days), created_at__lt=since))
        deltas = {"revenue": _delta(cur["revenue"], prev["revenue"]), "orders": _delta(n_orders, prev["orders"]),
                  "avg_order": _delta(cur["aov"], prev["aov"])}

    unit, series, ticks = _series(now, days)
    best = max(series, key=lambda p: p["total"], default=None)

    status_breakdown = [{"code": c, "label": l, "count": by_status.get(c, (0, 0))[0]} for c, l in Order.STATUS_CHOICES]
    for st in status_breakdown:
        st["pct"] = round(st["count"] * 100 / (n_orders or 1))

    payment_labels = dict(Order.PAYMENT_METHOD_CHOICES)
    pay_rows = list(sales.values("payment_method").annotate(n=Count("id"), t=Sum("total")).order_by("-t"))
    pay_peak = max((r["t"] for r in pay_rows), default=Decimal("1")) or Decimal("1")
    payments = [{"label": payment_labels.get(r["payment_method"], r["payment_method"]), "count": r["n"], "total": r["t"],
                 "pct": int(r["t"] / pay_peak * 100)} for r in pay_rows]

    # Weekday: Django's ExtractWeekDay is 1=Sunday..7=Saturday; convert to Mon..Sun.
    weekday_counts = [0] * 7
    for r in sales.annotate(wd=ExtractWeekDay("created_at")).values("wd").annotate(n=Count("id")):
        weekday_counts[(r["wd"] - 2) % 7] = r["n"]
    wk_peak = max(weekday_counts) or 1
    weekdays = [{"label": WEEKDAYS[i], "count": n, "pct": int(n / wk_peak * 100)} for i, n in enumerate(weekday_counts)]
    busiest = WEEKDAYS[weekday_counts.index(max(weekday_counts))] if any(weekday_counts) else None

    # Order value distribution in a single query using conditional counts.
    def in_bucket(lo, hi):
        cond = Q(total__gte=lo)
        return cond & Q(total__lt=hi) if hi is not None else cond
    counts = sales.aggregate(**{f"b{i}": Count("id", filter=in_bucket(lo, hi)) for i, (_, lo, hi) in enumerate(VALUE_BUCKETS)})
    value_rows = [{"label": label, "count": counts[f"b{i}"]} for i, (label, _, _) in enumerate(VALUE_BUCKETS)]
    v_peak = max((r["count"] for r in value_rows), default=0) or 1
    for r in value_rows:
        r["pct"] = int(r["count"] / v_peak * 100)

    top_products = list(items.values("product__name", "product__slug").annotate(units=Sum("quantity"), revenue=Sum(LINE_TOTAL)).order_by("-revenue")[:6])
    top_by_units = list(items.values("product__name", "product__slug").annotate(units=Sum("quantity")).order_by("-units", "product__name")[:6])
    cat_rows = list(items.values("product__category__name").annotate(units=Sum("quantity"), revenue=Sum(LINE_TOTAL)).order_by("-revenue")[:6])
    cat_total = sum(c["revenue"] for c in cat_rows) or Decimal("1")
    for c in cat_rows:
        c["pct"] = int(c["revenue"] / (cat_rows[0]["revenue"] or 1) * 100)
        c["share"] = round(c["revenue"] * 100 / cat_total)
    brand_rows = list(items.exclude(product__brand__isnull=True).exclude(product__brand="")
                      .values("product__brand").annotate(units=Sum("quantity"), revenue=Sum(LINE_TOTAL)).order_by("-revenue")[:6])
    b_peak = max((b["revenue"] for b in brand_rows), default=Decimal("1")) or Decimal("1")
    for b in brand_rows:
        b["pct"] = int(b["revenue"] / b_peak * 100)
    city_rows = list(sales.exclude(user__profile__city="").values("user__profile__city", "user__profile__state")
                     .annotate(n=Count("id"), t=Sum("total")).order_by("-t")[:6])
    c_peak = max((c["t"] for c in city_rows), default=Decimal("1")) or Decimal("1")
    for c in city_rows:
        c["pct"] = int(c["t"] / c_peak * 100)
    top_customers = list(sales.values("user__username").annotate(orders=Count("id"), spent=Sum("total")).order_by("-spent")[:5])

    unsold = Product.objects.filter(is_active=True, stock__gt=0).exclude(pk__in=items.values("product_id"))
    stagnant = list(unsold.order_by("-stock", "name")[:5])
    inventory = {"value": active["value"] or Decimal("0"), "out": active["out"], "unsold": unsold.count()}
    low_stock = list(Product.objects.filter(is_active=True, stock__lte=threshold).order_by("stock", "name")[:6])
    recent = list(Order.objects.select_related("user").order_by("-created_at")[:8])

    return {
        "section": "home", "period": period, "periods": list(PERIODS), "stats": stats, "deltas": deltas, "days": days,
        "series": series, "ticks": ticks, "chart_unit": unit, "best": best, "status_breakdown": status_breakdown,
        "payments": payments, "weekdays": weekdays, "busiest": busiest, "value_rows": value_rows,
        "top_products": top_products, "top_by_units": top_by_units, "top_categories": cat_rows, "top_brands": brand_rows,
        "top_cities": city_rows, "top_customers": top_customers, "inventory": inventory, "stagnant": stagnant,
        "low_stock": low_stock, "recent": recent, "threshold": threshold, "generated_at": now,
    }


def _parse_date(value):
    try:
        return datetime.strptime(value or "", "%Y-%m-%d").date()
    except ValueError:
        return None


@staff_required
def period_detail(request):
    """HTML fragment with the numbers behind one chart bar (a day, week or month)."""
    start = _parse_date(request.GET.get("start"))
    unit = request.GET.get("unit", "day")
    if not start or unit not in ("day", "week", "month"):
        return HttpResponseBadRequest("Invalid period")
    if unit == "day":
        end = start
    elif unit == "week":
        end = start + timedelta(days=6)
    else:
        end = (start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    orders = Order.objects.filter(created_at__date__gte=start, created_at__date__lte=end)
    sales = orders.filter(status__in=REVENUE_STATUSES)
    items = OrderItem.objects.filter(order__in=sales)
    revenue = sales.aggregate(t=Sum("total"))["t"] or Decimal("0")
    n_sales = sales.count()
    status_rows = {r["status"]: r["n"] for r in orders.values("status").annotate(n=Count("id"))}
    label = start.strftime("%B %Y") if unit == "month" else (f"{start:%b %d} – {end:%b %d, %Y}" if unit == "week" else f"{start:%A, %b %d, %Y}")
    return render(request, "dashboard/_period_detail.html", {
        "label": label, "unit": unit, "start": start, "end": end, "orders_total": orders.count(),
        "revenue": revenue, "avg": (revenue / n_sales) if n_sales else Decimal("0"),
        "units": items.aggregate(n=Sum("quantity"))["n"] or 0,
        "buyers": sales.values("user").distinct().count(),
        "statuses": [{"code": c, "label": l, "count": status_rows.get(c, 0)} for c, l in Order.STATUS_CHOICES],
        "top_products": list(items.values("product__name", "product__slug").annotate(units=Sum("quantity"), revenue=Sum(LINE_TOTAL)).order_by("-revenue")[:5]),
        "orders": orders.select_related("user").order_by("-created_at")[:8],
    })


# --------------------------------------------------------------------------- #
# Orders
# --------------------------------------------------------------------------- #
@staff_required
def orders(request):
    qs = Order.objects.select_related("user").annotate(item_count=Sum("items__quantity")).order_by("-created_at")
    status = request.GET.get("status", "")
    q = request.GET.get("q", "").strip()
    if status in dict(Order.STATUS_CHOICES):
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(Q(reference__icontains=q) | Q(user__username__icontains=q) | Q(user__email__icontains=q))
    date_from, date_to = _parse_date(request.GET.get("from")), _parse_date(request.GET.get("to"))
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)
    ranged = Order.objects.all()
    if date_from:
        ranged = ranged.filter(created_at__date__gte=date_from)
    if date_to:
        ranged = ranged.filter(created_at__date__lte=date_to)
    counts = {r["status"]: r["n"] for r in ranged.values("status").annotate(n=Count("id"))}
    return render(request, "dashboard/orders.html", {
        "section": "orders", "page": _page(request, qs), "status": status, "q": q,
        "date_from": date_from, "date_to": date_to,
        "range_qs": "".join(f"&{k}={v:%Y-%m-%d}" for k, v in (("from", date_from), ("to", date_to)) if v),
        "statuses": [(c, l, counts.get(c, 0)) for c, l in Order.STATUS_CHOICES],
        "total_count": sum(counts.values()), "qs": _querystring(request),
    })


@staff_required
def order_detail(request, ref):
    order = get_object_or_404(Order.objects.select_related("user", "user__profile").prefetch_related("items__product"), reference=ref)
    if request.method == "POST":
        new_status = request.POST.get("status", "")
        if new_status not in dict(Order.STATUS_CHOICES):
            messages.error(request, "Choose a valid status.")
        elif new_status == order.status:
            messages.info(request, "Status unchanged.")
        else:
            with transaction.atomic():
                order = Order.objects.select_for_update().get(pk=order.pk)
                if order.status == "cancelled":
                    messages.error(request, "A cancelled order can't be reopened. The stock has already been released.")
                    return redirect("dashboard:order_detail", ref=order.reference)
                if new_status == "cancelled":
                    for item in order.items.all():
                        Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)
                order.status = new_status
                order.save(update_fields=["status"])
            messages.success(request, f"Order {order.reference} marked {order.get_status_display().lower()}.")
        return redirect("dashboard:order_detail", ref=order.reference)
    order = get_object_or_404(Order.objects.select_related("user", "user__profile").prefetch_related("items__product"), reference=ref)
    return render(request, "dashboard/order_detail.html", {
        "section": "orders", "order": order, "statuses": Order.STATUS_CHOICES,
        "profile": getattr(order.user, "profile", None),
    })


# --------------------------------------------------------------------------- #
# Products
# --------------------------------------------------------------------------- #
@staff_required
def products(request):
    qs = Product.objects.select_related("category")
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    state = request.GET.get("state", "")
    sort = request.GET.get("sort", "newest")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(brand__icontains=q))
    if category:
        qs = qs.filter(category__slug=category)
    if state == "active":
        qs = qs.filter(is_active=True)
    elif state == "inactive":
        qs = qs.filter(is_active=False)
    elif state == "low":
        qs = qs.filter(is_active=True, stock__gt=0, stock__lte=settings.LOW_STOCK_THRESHOLD)
    elif state == "out":
        qs = qs.filter(stock=0)
    qs = qs.order_by({"newest": "-created_at", "name": "name", "stock": "stock", "price": "-price"}.get(sort, "-created_at"))
    return render(request, "dashboard/products.html", {
        "section": "products", "page": _page(request, qs), "q": q, "category": category, "state": state, "sort": sort,
        "categories": Category.objects.all(), "qs": _querystring(request), "threshold": settings.LOW_STOCK_THRESHOLD,
        "total_count": Product.objects.count(),
    })


@staff_required
def product_create(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        for pos, upload in enumerate(request.FILES.getlist("extra_images"), start=1):
            ProductImage.objects.create(product=product, image=upload, position=pos)
        messages.success(request, f'"{product.name}" was added.')
        return redirect("dashboard:products")
    return render(request, "store/product_detail_admin.html", {"form": form, "product": None, "section": "products"})


@staff_required
@require_POST
def product_toggle(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.is_active = not product.is_active
    product.save(update_fields=["is_active"])
    messages.success(request, f'"{product.name}" is now {"visible in" if product.is_active else "hidden from"} the shop.')
    return redirect(request.POST.get("next") or "dashboard:products")


@staff_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    try:
        product.delete()
        messages.success(request, f'"{name}" was deleted.')
    except ProtectedError:
        messages.error(request, f'"{name}" appears in past orders, so it can\'t be deleted. Hide it from the shop instead.')
    return redirect("dashboard:products")


# --------------------------------------------------------------------------- #
# Users
# --------------------------------------------------------------------------- #
@staff_required
def users(request):
    qs = User.objects.annotate(
        order_count=Count("order", distinct=True),
        spent=Sum("order__total", filter=Q(order__status__in=REVENUE_STATUSES)),
    )
    q = request.GET.get("q", "").strip()
    role = request.GET.get("role", "")
    if q:
        qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q))
    if role == "customers":
        qs = qs.filter(is_staff=False)
    elif role == "staff":
        qs = qs.filter(is_staff=True)
    elif role == "inactive":
        qs = qs.filter(is_active=False)
    return render(request, "dashboard/users.html", {
        "section": "users", "page": _page(request, qs.order_by("-date_joined")), "q": q, "role": role, "qs": _querystring(request),
        "total_count": User.objects.count(),
    })


@staff_required
def user_detail(request, pk):
    target = get_object_or_404(User.objects.select_related("profile"), pk=pk)
    orders = Order.objects.filter(user=target).annotate(item_count=Sum("items__quantity"))
    spent = orders.filter(status__in=REVENUE_STATUSES).aggregate(t=Sum("total"))["t"] or Decimal("0")
    return render(request, "dashboard/user_detail.html", {
        "section": "users", "target": target, "profile": getattr(target, "profile", None),
        "orders": orders[:10], "order_count": orders.count(), "spent": spent,
        "can_manage": target.pk != request.user.pk and not target.is_superuser,
        "can_promote": request.user.is_superuser and target.pk != request.user.pk,
    })


def _guard_target(request, pk):
    target = get_object_or_404(User, pk=pk)
    if target.pk == request.user.pk:
        messages.error(request, "You can't change your own account here.")
        return target, False
    return target, True


@staff_required
@require_POST
def user_toggle_active(request, pk):
    target, ok = _guard_target(request, pk)
    if ok and target.is_superuser:
        messages.error(request, "Superuser accounts can't be deactivated here.")
    elif ok:
        target.is_active = not target.is_active
        target.save(update_fields=["is_active"])
        messages.success(request, f'{target.username} was {"reactivated" if target.is_active else "deactivated"}.')
    return redirect("dashboard:user_detail", pk=pk)


@staff_required
@require_POST
def user_toggle_staff(request, pk):
    target, ok = _guard_target(request, pk)
    if ok and not request.user.is_superuser:
        messages.error(request, "Only a superuser can change staff access.")
    elif ok:
        target.is_staff = not target.is_staff
        target.save(update_fields=["is_staff"])
        messages.success(request, f'{target.username} {"now has" if target.is_staff else "no longer has"} staff access.')
    return redirect("dashboard:user_detail", pk=pk)


@staff_required
@require_POST
def user_delete(request, pk):
    target, ok = _guard_target(request, pk)
    if not ok:
        return redirect("dashboard:user_detail", pk=pk)
    if target.is_superuser:
        messages.error(request, "Superuser accounts can't be deleted here.")
    elif target.order_set.exists():
        messages.error(request, f"{target.username} has orders, so the account can't be deleted. Deactivate it instead.")
    else:
        name = target.username
        target.delete()
        messages.success(request, f"Account {name} was deleted.")
        return redirect("dashboard:users")
    return redirect("dashboard:user_detail", pk=pk)
