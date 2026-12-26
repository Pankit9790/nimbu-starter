"""See products, and let store staff change them."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from helpers import allow_only, not_built_yet
from models import Product

product_routes = Blueprint("products", __name__)


def product_to_dict(product):
    """Turn one product into a dictionary, because JSON cannot hold Python objects."""
    return {
        "id": product.id,
        "name": product.name,
        "price": product.price,
        "category": product.category,
        "in_stock": product.stock.quantity if product.stock else 0,
    }


@product_routes.get("/products")
def list_products():
    """Try /products and then /products?category=Dairy"""
    products = Product.query.order_by(Product.id)

    category = request.args.get("category")
    if category:
        products = products.filter_by(category=category)

    # TODO class 1 (together): add a search, so that /products?search=milk works.
    #   1. Read "search" from request.args, just like category above.
    #   2. If it is there: products = products.filter(Product.name.contains(search))

    # TODO class 2: show 10 products per page, with /products?page=2
    #   Hint: products.limit(10).offset(...)

    return jsonify([product_to_dict(product) for product in products])


@product_routes.post("/products")
@jwt_required()
def add_product():
    allow_only("store")

    # TODO class 1 homework: add a new product.
    #   1. Read name, price and category with read_json (see routes/auth.py).
    #   2. Stop with 400 if the price is not more than 0.
    #   3. Stop with 409 if a product with this name already exists.
    #   4. Save a Product row, and an Inventory row with quantity 0.
    #   5. Return the new product with status 201.
    not_built_yet("class 1 homework")


@product_routes.patch("/products/<int:product_id>")
@jwt_required()
def change_product(product_id):
    allow_only("store")

    # TODO class 2: change the name, price or category of one product.
    #   Return 404 if the product does not exist.
    not_built_yet("class 2")


@product_routes.patch("/inventory/<int:product_id>")
@jwt_required()
def change_stock(product_id):
    allow_only("store")

    # TODO class 2: set the stock of one product to a new quantity.
    #   Return 400 if the quantity is below 0.
    not_built_yet("class 2")
