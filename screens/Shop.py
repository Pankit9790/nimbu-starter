"""The customer's page: buy things, see orders, raise a complaint."""

import streamlit as st

from api_client import call_api, show_login, show_logout

st.set_page_config(page_title="Nimbu", page_icon="🍋")
st.title("🍋 Nimbu")
st.caption("Practice grocery app. No real money, no real delivery.")

show_login()
show_logout()

if st.session_state.role != "customer":
    st.info("This page is for customers. Open the Support page from the menu.")
    st.stop()

wallet = call_api("GET", "/wallet")
if wallet:
    st.metric("Practice wallet", f"₹{wallet['balance']}")

st.header("Buy something")
products = call_api("GET", "/products") or []
names = {product["name"]: product for product in products}

with st.form("order"):
    name = st.selectbox("Product", list(names))
    quantity = st.number_input("How many?", min_value=1, value=1)
    payment_method = st.radio("Pay with", ["wallet", "cash"])
    if st.form_submit_button("Place order"):
        order = call_api("POST", "/orders", {
            "items": [{"product_id": names[name]["id"], "quantity": int(quantity)}],
            "payment_method": payment_method,
        })
        if order:
            st.success(f"Order {order['id']} is placed. It costs ₹{order['total']}.")

# TODO class 7: a basket, so that one order can hold more than one product.

st.header("Your orders")
orders = call_api("GET", "/orders") or []
for order in orders:
    items = ", ".join(f"{item['quantity']} x {item['name']}" for item in order["items"])
    st.write(f"**Order {order['id']}** · {order['status']} · ₹{order['total']} · {items}")

if orders:
    st.header("Something wrong?")
    with st.form("complaint"):
        order_id = st.selectbox("Order", [order["id"] for order in orders])
        message = st.text_area("Tell us what happened")
        if st.form_submit_button("Send"):
            ticket = call_api("POST", "/tickets", {"order_id": order_id, "message": message})
            if ticket:
                st.info(ticket["messages"][-1]["message"])
