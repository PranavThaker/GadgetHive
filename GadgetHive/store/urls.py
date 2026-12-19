from django.urls import path
from . import views
app_name = "store"
urlpatterns = [
    path("",views.home,name="home"),
    path("products/",views.products,name="products"),
    path("category/<slug:slug>/",views.category,name="category"),
    path("product/<slug:slug>/",views.product,name="product_detail"),
    path("search/",views.search,name="search"),
    path("products/<int:pk>/edit/", views.product_edit, name="product_edit"),
    
]