"""The Nimbu web page. Customers see the shop, support staff see the complaints.

It only talks to the API, never to the database.
"""

import os

import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000")


def call_api(method, path, body=None):
    """Send a request to the API. Return the JSON, or None if something went wrong."""
    headers = {}
    if "token" in st.session_state:
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    answer = requests.request(method, API_URL + path, json=body, headers=headers)
    if answer.ok:
        return answer.json()

    st.error(answer.json().get("error", "Something went wrong"))
    return None


def show_login():
    with st.form("login"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            answer = call_api("POST", "/auth/login", {"email": email, "password": password})
            if answer:
                st.session_state.token = answer["token"]
                st.session_state.role = answer["role"]
                st.rerun()


def show_shop():
    wallet = call_api("GET", "/wallet")
    if wallet:
        st.metric("Practice wallet", f"₹{wallet['balance']}")

    show_order_form()

    st.header("Your orders")
    orders = call_api("GET", "/orders") or []
    for order in orders:
        items = ", ".join(f"{item['quantity']} x {item['name']}" for item in order["items"])
        st.write(f"**Order {order['id']}** · {order['status']} · ₹{order['total']} · {items}")

    if orders:
        show_complaint_form(orders)


def show_order_form():
    st.header("Buy something")
    products = call_api("GET", "/products") or []
    ids = {product["name"]: product["id"] for product in products}

    with st.form("order"):
        name = st.selectbox("Product", list(ids))
        quantity = st.number_input("How many?", min_value=1, value=1)
        payment_method = st.radio("Pay with", ["wallet", "cash"])
        if st.form_submit_button("Place order"):
            order = call_api("POST", "/orders", {
                "items": [{"product_id": ids[name], "quantity": int(quantity)}],
                "payment_method": payment_method,
            })
            if order:
                st.success(f"Order {order['id']} is placed. It costs ₹{order['total']}.")

    # TODO class 7: a basket, so that one order can hold more than one product.


def show_complaint_form(orders):
    st.header("Something wrong?")
    with st.form("complaint"):
        order_id = st.selectbox("Order", [order["id"] for order in orders])
        message = st.text_area("Tell us what happened")
        if st.form_submit_button("Send"):
            ticket = call_api("POST", "/tickets", {"order_id": order_id, "message": message})
            if ticket:
                st.info(ticket["messages"][-1]["message"])


def show_support_desk():
    st.header("Complaints waiting for a person")
    for ticket in call_api("GET", "/support/queue") or []:
        with st.expander(f"Ticket {ticket['id']} · order {ticket['order_id']} · {ticket['issue_type']}"):
            for message in ticket["messages"]:
                st.write(f"**{message['from']}:** {message['message']}")
            for refund in ticket["refunds"]:
                st.write(f"Refund {refund['id']}: ₹{refund['amount']} ({refund['reason']})")

                # TODO class 7: add an Approve and a Reject button here.
                #   They call PATCH /refunds/<id>, which you write in class 6.


# ------------------ the page starts here

st.set_page_config(page_title="Nimbu", page_icon="🍋")
st.title("🍋 Nimbu")
st.caption("Practice grocery app. No real money, no real delivery.")

if "token" not in st.session_state:
    show_login()
else:
    if st.sidebar.button("Log out"):
        st.session_state.clear()
        st.rerun()

    if st.session_state.role == "customer":
        show_shop()
    elif st.session_state.role == "support":
        show_support_desk()
    else:
        st.info("There is no page for this role yet.")
