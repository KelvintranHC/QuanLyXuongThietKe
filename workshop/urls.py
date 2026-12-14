from django.urls import path

from . import catalog, customer_views, invoice, overview, views

urlpatterns = [
    path("", views.order_list, name="order-list"),
    path("danh-muc/loai/", catalog.catalog_list, {"section": "types"}, name="type-list"),
    path("danh-muc/loai/tao/", catalog.catalog_edit, {"section": "types"}, name="type-create"),
    path("danh-muc/loai/<int:pk>/sua/", catalog.catalog_edit, {"section": "types"}, name="type-edit"),
    path("danh-muc/hinh/", catalog.catalog_list, {"section": "images"}, name="catalog-image-list"),
    path("danh-muc/hinh/tao/", catalog.catalog_edit, {"section": "images"}, name="catalog-image-create"),
    path("danh-muc/hinh/<int:pk>/sua/", catalog.catalog_edit, {"section": "images"}, name="catalog-image-edit"),
    path("danh-muc/hinh/<int:pk>/anh/", catalog.catalog_image_content, name="catalog-image-content"),
    path("tong-quan/", overview.owner_overview, name="overview"),
    path("viec-cua-toi/", views.my_work, name="my-work"),
    path("khach/tra-cuu/", customer_views.customer_access, name="customer-access"),
    path("khach/thoat/", customer_views.customer_exit, name="customer-exit"),
    path("khach/don/<int:pk>/", customer_views.customer_detail, name="customer-detail"),
    path("khach/don/<int:pk>/mau/<int:version>/anh/", customer_views.customer_design_image, name="customer-design-image"),
    path("khach/don/<int:pk>/phan-hoi/", customer_views.customer_review, name="customer-review"),
    path("don-hang/<int:pk>/mau/<int:version>/gui-khach/", customer_views.publish_customer_design, name="customer-publish"),
    path("don-hang/<int:pk>/lien-ket-khach/", customer_views.manage_customer_access, name="customer-share"),
    path("don-hang/tao/", views.order_create, name="order-create"),
    path("don-hang/<int:pk>/", views.order_detail, name="order-detail"),
    path("don-hang/<int:pk>/hoa-don.pdf", invoice.invoice_pdf, name="order-invoice"),
    path("don-hang/<int:pk>/huy/", views.order_cancel, name="order-cancel"),
    path("don-hang/<int:pk>/hinh/<slug:purpose>/", views.order_product_image, name="order-product-image"),
    path("don-hang/<int:pk>/san-pham/<int:line>/hinh/<slug:purpose>/", views.order_product_image, name="order-product-image"),
    path("don-hang/<int:pk>/phan-cong/", views.order_assignment, name="order-assignment"),
    path("don-hang/<int:pk>/sua/", views.order_edit, name="order-edit"),
    path("don-hang/<int:pk>/thao-tac/<slug:action>/", views.order_action, name="order-action"),
    path("don-hang/<int:pk>/mau/<int:version>/anh/", views.design_image, name="design-image"),
    path("don-hang/<int:pk>/anh-tham-khao/", views.reference_image, name="reference-image"),
]
