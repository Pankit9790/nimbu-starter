"""The support team's page: complaints that wait for a person."""

import streamlit as st

from api_client import call_api, show_login, show_logout

st.title("Support desk")

show_login()
show_logout()

if st.session_state.role != "support":
    st.info("This page is for support staff.")
    st.stop()

tickets = call_api("GET", "/support/queue") or []
st.write(f"{len(tickets)} complaints are waiting")

for ticket in tickets:
    with st.expander(f"Ticket {ticket['id']} · order {ticket['order_id']} · {ticket['issue_type']}"):
        for message in ticket["messages"]:
            st.write(f"**{message['from']}:** {message['message']}")
        for refund in ticket["refunds"]:
            st.write(f"Refund {refund['id']}: ₹{refund['amount']} ({refund['reason']})")

            # TODO class 7: add an Approve and a Reject button here.
            #   They call PATCH /refunds/<id>, which you write in class 6.
