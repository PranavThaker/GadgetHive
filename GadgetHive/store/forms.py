from django import forms
from .models import Product, Review

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ("category", "name", "slug", "brand", "description", "price", "compare_price", "stock", "image", "specifications", "is_active")

    def clean_slug(self):
        slug = self.cleaned_data.get("slug")
        if slug:
            return slug
        from django.utils.text import slugify
        base = slugify(self.cleaned_data.get("name") or self.data.get("name", "")) or "product"
        slug, n = base, 2
        while Product.objects.filter(slug=slug).exclude(pk=self.instance.pk).exists():
            slug, n = f"{base}-{n}", n + 1
        return slug

    def clean_specifications(self):
        value = self.cleaned_data.get("specifications") or {}
        if not isinstance(value, dict) or any(not isinstance(v, (str, int, float)) for v in value.values()):
            raise forms.ValidationError('Use a JSON object of label/value pairs, e.g. {"RAM": "8 GB", "Storage": "256 GB"}.')
        return value

    def clean(self):
        cleaned = super().clean()
        price, compare = cleaned.get("price"), cleaned.get("compare_price")
        if price is not None and compare is not None and compare <= price:
            self.add_error("compare_price", "Compare price must be higher than the selling price.")
        return cleaned

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False
        self.fields["slug"].help_text = "Leave blank to generate from the name."
        self.fields["specifications"].widget.attrs.update({"rows": 6, "spellcheck": "false"})
        self.fields["specifications"].help_text = 'JSON, e.g. {"RAM": "8 GB", "Storage": "256 GB"}. Shown on the product page.'
        if self.instance and self.instance.pk:
            import json
            self.initial["specifications"] = json.dumps(self.instance.specifications or {}, indent=2)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Textarea, forms.NumberInput, forms.URLInput, forms.EmailInput, forms.Select, forms.ClearableFileInput)):
                field.widget.attrs.update({'class': 'form-control'})
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': 'form-check-input'})


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("rating", "comment")
        widgets = {
            "rating": forms.RadioSelect(choices=[(i, f"{i} star{'s' if i > 1 else ''}") for i in range(5, 0, -1)]),
            "comment": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Share your experience (optional)"}),
        }
