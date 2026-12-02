from django.conf import settings
from django.db import models


class Carrito(models.Model):
    """Carrito de compras activo por usuario."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="carrito"
    )
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Carrito"
        verbose_name_plural = "Carritos"

    def __str__(self):
        return f"Carrito de {self.user.username}"


class ItemCarrito(models.Model):
    """Producto y cantidad dentro de un carrito."""
    carrito = models.ForeignKey(Carrito, on_delete=models.CASCADE, related_name="items")
    producto = models.ForeignKey(
        "feria.Producto", on_delete=models.CASCADE, related_name="items_carrito"
    )
    cantidad = models.PositiveIntegerField(default=1)

    class Meta:
        verbose_name = "Ítem de carrito"
        verbose_name_plural = "Ítems de carrito"
        constraints = [
            models.UniqueConstraint(
                fields=["carrito", "producto"], name="producto_unico_por_carrito"
            )
        ]

    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre}"


class Orden(models.Model):
    """Orden de compra con su estado y los datos del pago."""
    PENDIENTE = "pendiente"
    PAGADA = "pagada"
    RECHAZADA = "rechazada"
    CANCELADA = "cancelada"
    ESTADOS = [
        (PENDIENTE, "Pendiente"),
        (PAGADA, "Pagada"),
        (RECHAZADA, "Rechazada"),
        (CANCELADA, "Cancelada"),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ordenes"
    )
    estado = models.CharField(max_length=10, choices=ESTADOS, default=PENDIENTE)
    total = models.PositiveIntegerField(default=0)
    buy_order = models.CharField(max_length=26, unique=True)  # límite de Webpay
    token_webpay = models.CharField(max_length=100, blank=True)
    codigo_autorizacion = models.CharField(max_length=20, blank=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Orden"
        verbose_name_plural = "Órdenes"

    def __str__(self):
        return f"Orden {self.buy_order} ({self.get_estado_display()})"


class DetalleOrden(models.Model):
    """Línea de una orden: copia el nombre, el precio y la unidad al comprar."""
    orden = models.ForeignKey(Orden, on_delete=models.CASCADE, related_name="detalles")
    producto = models.ForeignKey(
        "feria.Producto", on_delete=models.PROTECT, related_name="detalles_orden"
    )
    nombre_producto = models.CharField(max_length=100)
    precio_unitario = models.PositiveIntegerField()
    cantidad = models.PositiveIntegerField(default=1)
    unidad = models.CharField(max_length=2, default="un")

    class Meta:
        verbose_name = "Detalle de orden"
        verbose_name_plural = "Detalles de orden"

    @property
    def subtotal(self):
        return self.precio_unitario * self.cantidad

    def __str__(self):
        return f"{self.cantidad} x {self.nombre_producto}"
