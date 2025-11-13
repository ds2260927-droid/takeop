 import streamlit as st
from pymongo import MongoClient
from datetime import datetime

# MongoDB setup
client = MongoClient(st.secrets["mongo"]["uri"])
db = client["takeIT"]
users_col = db["users"]
delivery_col = db["delivery"]
orders_col = db["orders"]
inventory_col = db["inventory"]

# Admin credentials
ADMIN_USERNAME = "dineshS"
ADMIN_PASSWORD = "dinesh189"

# Load inventory if empty
if inventory_col.count_documents({}) == 0:
    items = [
        {"name": "Rice", "image": "https://i.imgur.com/1.jpg", "unit": "kg"},
        {"name": "Wheat Flour", "image": "https://i.imgur.com/2.jpg", "unit": "kg"},
        {"name": "Sugar", "image": "https://i.imgur.com/3.jpg", "unit": "kg"},
        {"name": "Milk", "image": "https://i.imgur.com/4.jpg", "unit": "liter"},
        {"name": "Eggs", "image": "https://i.imgur.com/5.jpg", "unit": "dozen"},
        {"name": "Bread", "image": "https://i.imgur.com/6.jpg", "unit": "packet"},
        {"name": "Cooking Oil", "image": "https://i.imgur.com/7.jpg", "unit": "liter"},
        {"name": "Salt", "image": "https://i.imgur.com/8.jpg", "unit": "kg"},
        {"name": "Tea Powder", "image": "https://i.imgur.com/9.jpg", "unit": "250g"},
        {"name": "Coffee Powder", "image": "https://i.imgur.com/10.jpg", "unit": "250g"},
        {"name": "Potatoes", "image": "https://i.imgur.com/11.jpg", "unit": "kg"},
        {"name": "Onions", "image": "https://i.imgur.com/12.jpg", "unit": "kg"},
        {"name": "Tomatoes", "image": "https://i.imgur.com/13.jpg", "unit": "kg"},
        {"name": "Green Chillies", "image": "https://i.imgur.com/14.jpg", "unit": "100g"},
        {"name": "Detergent", "image": "https://i.imgur.com/15.jpg", "unit": "packet"},
    ]
    inventory_col.insert_many(items)

# Login system
st.title("🛒 takeIT Grocery Delivery")

role = st.selectbox("Select your role", ["User", "Admin", "Delivery Man"])

def login_or_signup(collection, role_name):
    action = st.radio(f"{role_name} Action", ["Login", "Signup"])
    username = st.text_input(f"{role_name} Username")
    password = st.text_input(f"{role_name} Password", type="password")
    if action == "Signup":
        if st.button("Create Account"):
            if collection.find_one({"username": username}):
                st.error("Username already exists.")
            else:
                collection.insert_one({"username": username, "password": password})
                st.success("Account created!")
    else:
        if st.button("Login"):
            user = collection.find_one({"username": username, "password": password})
            if user:
                st.session_state["user"] = username
                st.session_state["role"] = role_name
                st.success(f"Welcome {username}!")
            else:
                st.error("Invalid credentials.")

if "user" not in st.session_state:
    if role == "Admin":
        username = st.text_input("Admin Username")
        password = st.text_input("Admin Password", type="password")
        if st.button("Login"):
            if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
                st.session_state["user"] = username
                st.session_state["role"] = "Admin"
                st.success("Welcome Admin!")
            else:
                st.error("Invalid admin credentials.")
    elif role == "User":
        login_or_signup(users_col, "User")
    elif role == "Delivery Man":
        login_or_signup(delivery_col, "Delivery Man")
else:
    st.subheader(f"{st.session_state['role']} Dashboard")

    if st.session_state["role"] == "User":
        cart = {}
        for item in inventory_col.find():
            st.image(item["image"], width=100)
            qty = st.number_input(f"{item['name']} ({item['unit']})", min_value=0, step=1, key=item["name"])
            if qty > 0:
                cart[item["name"]] = {"qty": qty, "unit": item["unit"]}
        if st.button("Place Order"):
            orders_col.insert_one({
                "user": st.session_state["user"],
                "items": cart,
                "status": "Pending",
                "timestamp": datetime.now(),
                "assigned_to": None
            })
            st.success("Order placed! Will be delivered in 20 minutes.")

    elif st.session_state["role"] == "Admin":
        st.write("### Users")
        for u in users_col.find():
            st.write(u["username"])
        st.write("### Delivery Men")
        for d in delivery_col.find():
            st.write(d["username"])
        st.write("### Orders")
        for o in orders_col.find():
            st.write(f"User: {o['user']}, Status: {o['status']}")
            if o["assigned_to"]:
                st.write(f"Assigned to: {o['assigned_to']}")
            else:
                delivery_list = [d["username"] for d in delivery_col.find()]
                assign = st.selectbox(f"Assign to (Order by {o['user']})", delivery_list, key=str(o["_id"]))
                if st.button(f"Assign Order {o['_id']}", key=f"assign_{o['_id']}"):
                    orders_col.update_one({"_id": o["_id"]}, {"$set": {"assigned_to": assign}})
                    st.success(f"Assigned to {assign}")

    elif st.session_state["role"] == "Delivery Man":
        st.write("### Assigned Orders")
        for o in orders_col.find({"assigned_to": st.session_state["user"]}):
            st.write(f"Order from {o['user']}")
            for item, detail in o["items"].items():
                st.write(f"{item}: {detail['qty']} {detail['unit']}")
            if o["status"] != "Delivered":
                if st.button(f"Mark Delivered {o['_id']}", key=f"deliver_{o['_id']}"):
                    orders_col.update_one({"_id": o["_id"]}, {"$set": {"status": "Delivered"}})
                    st.success("Order marked as delivered.")
