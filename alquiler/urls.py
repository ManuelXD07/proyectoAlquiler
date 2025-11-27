from django.urls import path
from django.urls import reverse_lazy
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("", views.index, name="index"),
    path("catalogo/", views.catalogo, name="catalogo"),
  # CRUD de productos (solo admin)
   path("productos/nuevo/", views.producto_nuevo, name="producto_nuevo"),
    path("productos/<int:idproducto>/editar/", views.producto_editar, name="producto_editar"),
    path("productos/<int:idproducto>/eliminar/", views.producto_eliminar, name="producto_eliminar"),


    # 👉 NUEVO: lista de alquileres
    path("alquileres/", views.alquiler_lista, name="alquiler_lista"),
  path("pagos/", views.pagos_lista, name="pagos_lista"), 
   path("pagos/nuevo/<int:idalquiler>/", views.pago_nuevo, name="pago_nuevo"), 
    path("alquiler/nuevo/", views.alquiler_nuevo, name="alquiler_nuevo"),
    path("devolucion/", views.devoluciones_solicitar, name="devoluciones_solicitar"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register_view, name="register"),
      path("aceptar-terminos/", views.aceptar_terminos, name="aceptar_terminos"),
      path("moras/", views.moras_admin, name="moras_admin"),
       path("reportes/", views.reportes, name="reportes"),
       path("reportes/exportar/excel/", views.exportar_reporte_excel, name="exportar_reporte_excel"),
         path("reportes/exportar/pdf/", views.exportar_reporte_pdf, name="exportar_reporte_pdf"),
          path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="alquiler/password_reset_form.html",
            email_template_name="alquiler/password_reset_email.html",
            subject_template_name="alquiler/password_reset_subject.txt",
            success_url=reverse_lazy("password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="alquiler/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="alquiler/password_reset_confirm.html",
            success_url=reverse_lazy("password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="alquiler/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
]
