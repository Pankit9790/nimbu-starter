"""Numbers for the store."""

from flask import Blueprint
from flask_jwt_extended import jwt_required

from helpers import allow_only, not_built_yet

report_routes = Blueprint("reports", __name__)


@report_routes.get("/reports/daily")
@jwt_required()
def daily_report():
    allow_only("store")

    # TODO class 4: for each day, show the number of orders, the total sales,
    #   the late orders and the refunds.
    #   First write the SQL in MySQL Workbench with GROUP BY DATE(placed_at).
    #   When it is right, bring it here with db.session.execute(text("...")).
    not_built_yet("class 4")
