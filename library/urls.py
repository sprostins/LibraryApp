from django.urls import path

from library import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path("items/", views.catalog, name="catalog"),
    path("items/add/", views.add_item, name="add_item"),
    path("items/<int:item_id>/edit/", views.edit_item, name="edit_item"),
    path("items/<int:item_id>/", views.item_detail, name="item_detail"),
    path("items/<int:item_id>/copies/add/", views.add_copy, name="add_copy"),
    path("items/inactive/", views.inactive_items, name="inactive_items"),
    path("items/<int:item_id>/deactivate/", views.deactivate_item, name="deactivate_item"),
    path("items/<int:item_id>/activate/", views.activate_item, name="activate_item"),

    path("copies/<int:copy_id>/deactivate/", views.deactivate_copy, name="deactivate_copy"),
    path("copies/<int:copy_id>/activate/", views.activate_copy, name="activate_copy"),

    path("readers/", views.readers, name="readers"),
    path("readers/<int:reader_id>/edit/", views.edit_reader, name="edit_reader"),
    path("readers/<int:reader_id>/", views.reader_detail, name="reader_detail"),
    path("readers/inactive/", views.inactive_readers, name="inactive_readers"),
    path("readers/<int:reader_id>/deactivate/", views.deactivate_reader, name="deactivate_reader"),
    path("readers/<int:reader_id>/activate/", views.activate_reader, name="activate_reader"),

    path("loans/", views.loans, name="loans"),
    path("loans/<int:loan_id>/return/", views.return_loan, name="return_loan"),
    path("loans/<int:loan_id>/extend/", views.extend_loan, name="extend_loan"),
    path("read/<str:token>/", views.read_digital, name="read_digital"),

    path("reservations/", views.reservations, name="reservations"),
    path("reservations/<int:reservation_id>/loan/", views.loan_reservation, name="loan_reservation"),
    path("reservations/<int:reservation_id>/cancel/", views.cancel_reservation, name="cancel_reservation"),
]
