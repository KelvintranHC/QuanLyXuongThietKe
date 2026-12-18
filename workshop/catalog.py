from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from .access import Role, image_response, manager_required, role_for
from .forms import validate_image
from .models import ProductImage, ProductType


class ProductTypeForm(forms.ModelForm):
    class Meta:
        model = ProductType
        fields = ("name", "description", "active")
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = ("name", "product_type", "image", "description", "active")
        widgets = {
            "image": forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_image(self):
        return validate_image(self.cleaned_data["image"])


def allow_catalog(request):
    if not request.user.is_staff and role_for(request.user) != Role.SALES:
        raise PermissionDenied


@login_required
@require_safe
def catalog_list(request, section):
    allow_catalog(request)
    is_image = section == "images"
    items = ProductImage.objects.select_related("product_type") if is_image else ProductType.objects.all()
    search = request.GET.get("q", "").strip()[:120]
    state = request.GET.get("state", "")
    product_types = list(ProductType.objects.all()) if is_image else []
    type_id = request.GET.get("product_type", "")
    selected_type = next((item for item in product_types if str(item.pk) == type_id), None)
    if search:
        items = items.filter(Q(name__icontains=search) | Q(description__icontains=search))
    if state in ("active", "inactive"):
        items = items.filter(active=state == "active")
    if selected_type:
        items = items.filter(product_type=selected_type)
    return render(request, "workshop/catalog_list.html", {
        "items": Paginator(items, 15).get_page(request.GET.get("page")), "images": is_image,
        "title": "Danh sách hình ảnh sản phẩm" if is_image else "Danh sách loại sản phẩm",
        "search": search, "state": state, "product_types": product_types, "selected_type": selected_type,
    })


@manager_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def catalog_edit(request, section, pk=None):
    is_image = section == "images"
    model, form_class = (ProductImage, ProductImageForm) if is_image else (ProductType, ProductTypeForm)
    items = model.objects.select_for_update() if request.method == "POST" else model.objects.all()
    item = get_object_or_404(items, pk=pk) if pk is not None else None
    form = form_class(
        request.POST if request.method == "POST" else None, request.FILES or None, instance=item,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Đã lưu danh mục.")
        return redirect("catalog-image-list" if is_image else "type-list")
    title = f"{'Sửa' if item else 'Thêm'} {'hình ảnh sản phẩm' if is_image else 'loại sản phẩm'}"
    return render(request, "workshop/catalog_form.html", {"form": form, "title": title, "images": is_image})


@login_required
@require_safe
def catalog_image_content(request, pk):
    allow_catalog(request)
    return image_response(get_object_or_404(ProductImage, pk=pk).image)
