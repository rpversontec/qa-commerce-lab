"""Lab 8.1 · Pruebas que fallaron anoche en CI.

Tres pruebas, tres causas distintas. Antes de tocar nada: ¿cuál es un defecto de la app,
cuál un defecto de la prueba y cuál es inestable? Cada una se resuelve de forma diferente.
"""
import pytest
from playwright.sync_api import Page, expect

from tests.web.conftest import iniciar_sesion
from tests.web.pages.paginas import CarritoPage, CheckoutPage, ProductoPage


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="BUG-04: el error de dirección expone nombre y teléfono del cliente (RNF-04)")
def test_error_de_direccion_sin_datos_personales(page: Page):  # RNF-04
    iniciar_sesion(page, "ana.garcia@example.com", "Password123")
    ProductoPage(page).abrir(4).agregar(1)
    CheckoutPage(page).abrir().enviar_direccion(**{"Código postal": "640"})

    error = page.locator("#checkout-error")
    expect(error).not_to_be_empty()
    expect(error).not_to_contain_text("Ana")
    expect(error).not_to_contain_text("8112345678")


def test_subtotal_con_tres_teclados(page: Page):  # CA-09.2
    iniciar_sesion(page, "ana.garcia@example.com", "Password123")
    ProductoPage(page).abrir(4).agregar(3)  # Teclado Mecánico Kappa, $1,299.00
    carrito = CarritoPage(page).abrir()

    expect(carrito.subtotal).to_have_text("$3,897.00")  # CA-09.2: $1,299.00 × 3


def test_total_tras_cambiar_cantidad(page: Page):  # CA-07.1, CA-07.4, CA-09.4, RN-08
    iniciar_sesion(page, "ana.garcia@example.com", "Password123")
    ProductoPage(page).abrir(4).agregar(1)
    CarritoPage(page).abrir()

    cantidad = page.get_by_label("Cantidad de Teclado Mecánico Kappa")
    cantidad.fill("2")
    cantidad.press("Tab")
    # CA-07.4, CA-09.4 y RN-08: $1,299.00 × 2, sin descuento y con envío gratis.
    expect(page.locator("#sum-total")).to_have_text("$2,598.00")
