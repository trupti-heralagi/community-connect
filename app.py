
import streamlit as st
import pandas as pd

from database import init_db
from security import hash_password, verify_password, valid_email

from services.data import (
    create_user,
    get_user_by_email,
    create_offer,
    create_request,
    list_offers,
    list_requests,
    list_my_offers,
    update_offer_status,
    upsert_volunteer,
    create_organisation,
    list_organisations,
    dashboard_stats
)

st.set_page_config(
    page_title="Community Connect",
    page_icon="🤝",
    layout="wide"
)

init_db()

# -------------------- DESIGN --------------------

st.markdown("""
<style>
.stApp {
    background: #F7F8FC;
}
.block-container {
    padding-top: 1.5rem;
    max-width: 1250px;
}
.hero {
    padding: 1.5rem 1.7rem;
    border-radius: 22px;
    color: white;
    background: linear-gradient(110deg,#243B7A,#5865C9 55%,#7B61B5);
    margin-bottom: 1rem;
}
.hero h1 {
    font-size: 2.35rem;
    margin: 0;
}
.hero p {
    font-size: 1.02rem;
    margin: .35rem 0 0;
}
.sector {
    border-radius: 22px;
    padding: 1.35rem;
    min-height: 250px;
    color: #182230;
    border: 1px solid rgba(20,30,50,.08);
}
.food {
    background: linear-gradient(145deg,#E7F8EA,#C9F0D2);
}
.blood {
    background: linear-gradient(145deg,#FFE8EA,#FFC9CE);
}
.sector-emoji {
    font-size: 4.8rem;
    line-height: 1.1;
}
.sector h2 {
    font-size: 1.65rem;
    margin: .4rem 0;
}
.metric {
    background: white;
    border: 1px solid #E6E9F0;
    border-radius: 16px;
    padding: 1rem 1.1rem;
    box-shadow: 0 3px 12px rgba(20,30,60,.04);
}
.small-muted {
    color: #667085;
    font-size: .9rem;
}
div.stButton > button {
    border-radius: 12px;
    min-height: 2.6rem;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


# -------------------- COMMON FUNCTIONS --------------------

def rerun():
    st.rerun()


def current_user():
    return st.session_state.get("user")


def hero():
    st.markdown("""
    <div class="hero">
        <h1>🤝 Community Connect</h1>
        <p>Connecting people who can help with people who need help.</p>
    </div>
    """, unsafe_allow_html=True)


def require_login():
    if not current_user():
        st.warning("Please log in or create an account to use this feature.")
        if st.button("Go to Login"):
            st.session_state.page = "Login"
            rerun()
        return False
    return True


# -------------------- SIGN UP --------------------

def signup():

    st.subheader("Create your Community Connect Account")

    with st.form("signup_form"):

        name = st.text_input("Full Name")
        email = st.text_input("Email Address")
        phone = st.text_input("Phone Number")
        city = st.text_input("City")

        role = st.selectbox(
            "Select Your Account Role",
            [
                "Donor",
                "Receiver",
                "Volunteer",
                "NGO / Blood Bank"
            ]
        )

        password = st.text_input(
            "Password",
            type="password"
        )

        confirm = st.text_input(
            "Confirm Password",
            type="password"
        )

        consent = st.checkbox(
            "I agree to use this platform responsibly."
        )

        submitted = st.form_submit_button(
            "Create Account",
            use_container_width=True
        )

    if submitted:

        if not all([
            name.strip(),
            email.strip(),
            phone.strip(),
            city.strip(),
            password,
            confirm
        ]):
            st.error("Please fill in all required fields.")

        elif not valid_email(email):
            st.error("Please enter a valid email address.")

        elif len(password) < 8:
            st.error("Password must contain at least 8 characters.")

        elif password != confirm:
            st.error("Passwords do not match.")

        elif not consent:
            st.error("Please accept the responsible-use statement.")

        else:
            try:
                hashed, salt = hash_password(password)

                create_user(
                    name.strip(),
                    email.strip(),
                    phone.strip(),
                    city.strip(),
                    role,
                    hashed,
                    salt
                )

                st.success("Account created successfully! Please log in.")
                st.session_state.page = "Login"
                st.rerun()

            except ValueError as e:
                st.error(str(e))

            except Exception:
                st.error(
                    "Account creation failed. "
                    "This email may already be registered."
                )


# -------------------- LOGIN --------------------

def login():

    st.subheader("Welcome Back!")
    st.write("Enter your registered email address and password.")

    with st.form("login_form"):

        email = st.text_input(
            "Email Address",
            placeholder="Enter your email"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

    if submitted:

        if not email.strip() or not password:
            st.error("Please enter both email and password.")

        else:
            user = get_user_by_email(email.strip())

            if user and verify_password(
                password,
                user["password_hash"],
                user["password_salt"]
            ):

                st.session_state.user = {
                    k: user[k]
                    for k in [
                        "id",
                        "full_name",
                        "email",
                        "phone",
                        "city",
                        "role"
                    ]
                }

                # FIX: Set the page before rerunning.
                # The radio widget uses a separate key.
                st.session_state.page = "Dashboard"

                st.success("Login successful!")
                st.rerun()

            else:
                st.error("Incorrect email or password.")


# -------------------- HOME PAGE --------------------

def show_home():

    hero()

    st.markdown("### Choose How You Want to Participate")

    col1, col2 = st.columns(2, gap="large")

    with col1:

        st.markdown("""
        <div class="sector food">
            <div class="sector-emoji">🥗🍎</div>
            <h2>Food Support</h2>
            <p>Share surplus food or find food support in your community.</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button(
            "Explore Food Support",
            key="home_food",
            use_container_width=True
        ):
            st.session_state.page = "Food"
            rerun()

    with col2:

        st.markdown("""
        <div class="sector blood">
            <div class="sector-emoji">🩸❤️</div>
            <h2>Blood Donation</h2>
            <p>Offer to donate blood or seek information about blood support.</p>
        </div>
        """, unsafe_allow_html=True)

        if st.button(
            "Explore Blood Support",
            key="home_blood",
            use_container_width=True
        ):
            st.session_state.page = "Blood"
            rerun()

    st.markdown("### How Community Connect Works")

    c1, c2, c3 = st.columns(3)

    c1.info("**Donors** publish offers of food or willingness to donate blood.")

    c2.info("**Receivers** submit requests and browse open offers.")

    c3.info("**Volunteers and organisations** help coordinate community support.")

    st.caption(
        "Community Connect is a coordination platform. "
        "It does not automatically verify medical eligibility, blood stock, "
        "food safety or organisation identity."
    )

    with st.expander("Official Guidance and External Resources"):

        st.markdown(
            "- [e-RaktKosh — Government of India blood services]"
            "(https://eraktkosh.mohfw.gov.in/eraktkoshPortal/)"
        )

        st.markdown(
            "- [Before You Donate Blood]"
            "(https://eraktkosh.mohfw.gov.in/BLDAHIMS/bloodbank/donateblood.cnt)"
        )

        st.markdown(
            "- [FSSAI Surplus Food Regulations]"
            "(https://www.fssai.gov.in/upload/uploadfiles/files/Gazette_Notification_Surplus_Food_06_08_2019.pdf)"
        )


# -------------------- DONATION OFFERS --------------------

def offer_page(category):

    icon = "🥗" if category == "Food" else "🩸"

    st.title(f"{icon} {category} Donation Offers")

    st.write(
        "Browse current offers submitted by registered donors."
    )

    city = st.text_input(
        "Filter by City",
        key=f"offer_city_{category}"
    )

    rows = list_offers(category, city.strip() or None)

    if rows:

        for r in rows:

            with st.container(border=True):

                st.subheader(r["title"])

                st.write(r["details"])

                st.caption(
                    f"City: {r['city']} | "
                    f"Quantity: {r['quantity']} | "
                    f"Donor: {r['donor_name']} | "
                    f"Phone: {r['contact_phone']}"
                )

                st.caption(
                    f"Status: {r['status']} | "
                    f"Posted: {r['created_at']}"
                )

    else:

        st.info("No open offers have been submitted yet.")

    st.divider()

    st.subheader("Submit a Donation Offer")

    if not require_login():
        return

    if current_user()["role"] not in [
        "Donor",
        "NGO / Blood Bank"
    ]:
        st.warning(
            "Only Donor or NGO / Blood Bank accounts can publish offers."
        )
        return

    with st.form(f"offer_{category}"):

        title = st.text_input("Offer Title")

        details = st.text_area("Description")

        quantity = st.text_input(
            "Quantity / Availability"
        )

        city2 = st.text_input(
            "City",
            value=current_user()["city"]
        )

        phone = st.text_input(
            "Contact Phone",
            value=current_user()["phone"]
        )

        ok = st.form_submit_button(
            "Publish Offer",
            use_container_width=True
        )

    if ok:

        if not all([
            title.strip(),
            details.strip(),
            quantity.strip(),
            city2.strip(),
            phone.strip()
        ]):
            st.error("Please complete all fields.")

        else:

            if category == "Blood":
                st.warning(
                    "This is a willingness-to-donate listing, "
                    "not confirmed blood supply. Contact a licensed "
                    "blood bank or hospital for screening and donation."
                )

            create_offer(
                current_user()["id"],
                category,
                title.strip(),
                details.strip(),
                quantity.strip(),
                city2.strip(),
                phone.strip()
            )

            st.success("Your offer has been saved.")

            rerun()


# -------------------- REQUESTS --------------------

def request_page(category):

    icon = "🥗" if category == "Food" else "🩸"

    st.title(f"{icon} Request {category} Support")

    if not require_login():
        return

    with st.form(f"request_{category}"):

        details = st.text_area(
            "What support do you need?"
        )

        quantity = st.text_input(
            "Quantity / Details"
        )

        city = st.text_input(
            "City",
            value=current_user()["city"]
        )

        phone = st.text_input(
            "Contact Phone",
            value=current_user()["phone"]
        )

        urgency = st.selectbox(
            "Urgency",
            ["Normal", "Urgent"]
        )

        ok = st.form_submit_button(
            "Submit Request",
            use_container_width=True
        )

    if ok:

        if not all([
            details.strip(),
            quantity.strip(),
            city.strip(),
            phone.strip()
        ]):
            st.error("Please complete all fields.")

        else:

            create_request(
                current_user()["id"],
                category,
                details.strip(),
                quantity.strip(),
                city.strip(),
                phone.strip(),
                urgency
            )

            st.success("Your request has been saved.")

            rerun()


# -------------------- FOOD PAGE --------------------

def food_page():

    st.title("🥗 Food Support")

    tab1, tab2 = st.tabs([
        "Find Food Offers",
        "Request Food Support"
    ])

    with tab1:
        offer_page("Food")

    with tab2:
        request_page("Food")


# -------------------- BLOOD PAGE --------------------

def blood_page():

    st.title("🩸 Blood Donation Support")

    st.warning(
        "This platform does not show live blood stock "
        "or determine donor eligibility. Contact a licensed "
        "blood bank or hospital for urgent needs."
    )

    tab1, tab2 = st.tabs([
        "Find Donor Offers",
        "Request Blood Support"
    ])

    with tab1:
        offer_page("Blood")

    with tab2:
        request_page("Blood")


# -------------------- VOLUNTEER PAGE --------------------

def volunteer_page():

    st.title("🙋 Volunteer Centre")

    if not require_login():
        return

    if current_user()["role"] != "Volunteer":
        st.info("This page is for Volunteer accounts.")
        return

    with st.form("volunteer_form"):

        availability = st.selectbox(
            "Availability",
            [
                "Available now",
                "Weekends",
                "Evenings",
                "Occasionally"
            ]
        )

        area = st.text_input(
            "Areas / City You Can Serve",
            value=current_user()["city"]
        )

        skills = st.text_area(
            "Skills or Support You Can Offer"
        )

        ok = st.form_submit_button(
            "Save Availability"
        )

    if ok:

        upsert_volunteer(
            current_user()["id"],
            availability,
            area,
            skills
        )

        st.success("Volunteer availability saved.")


# -------------------- NGO PAGE --------------------

def ngo_page():

    st.title("🏢 Organisation Portal")

    if not require_login():
        return

    if current_user()["role"] != "NGO / Blood Bank":
        st.info(
            "Please log in with an NGO / Blood Bank account."
        )
        return

    with st.form("org_form"):

        name = st.text_input("Organisation Name")

        typ = st.selectbox(
            "Organisation Type",
            [
                "Food NGO",
                "Licensed Blood Bank",
                "Hospital",
                "Community Organisation"
            ]
        )

        address = st.text_area("Full Address")

        city = st.text_input(
            "City",
            value=current_user()["city"]
        )

        phone = st.text_input(
            "Public Contact Number",
            value=current_user()["phone"]
        )

        website = st.text_input(
            "Official Website (Optional)"
        )

        ok = st.form_submit_button(
            "Submit Organisation Profile"
        )

    if ok:

        if not all([
            name.strip(),
            address.strip(),
            city.strip(),
            phone.strip()
        ]):
            st.error("Complete all required fields.")

        else:

            create_organisation(
                current_user()["id"],
                name.strip(),
                typ,
                address.strip(),
                city.strip(),
                phone.strip(),
                website.strip()
            )

            st.success(
                "Organisation profile submitted. Verification status: Pending."
            )

            rerun()

    st.subheader("Your Submitted Organisation Profiles")

    rows = [
        x for x in list_organisations()
        if x["user_id"] == current_user()["id"]
    ]

    if rows:

        st.dataframe(
            pd.DataFrame(rows)[[
                "organisation_name",
                "organisation_type",
                "city",
                "verification_status",
                "created_at"
            ]],
            use_container_width=True
        )

    else:

        st.info("You have not submitted an organisation profile yet.")


# -------------------- DASHBOARD --------------------

def dashboard_page():

    st.title("📊 Community Dashboard")

    st.caption(
        "Live summary of records currently stored in the database."
    )

    stats = dashboard_stats()

    cols = st.columns(4)

    metrics = [
        ("Food Offers", stats["food_offers"], "🥗"),
        ("Blood Offers", stats["blood_offers"], "🩸"),
        ("Food Requests", stats["food_requests"], "🍱"),
        ("Blood Requests", stats["blood_requests"], "❤️")
    ]

    for col, (label, value, emoji) in zip(cols, metrics):

        with col:

            st.markdown(
                f"""
                <div class="metric">
                    <div style="font-size:2rem">{emoji}</div>
                    <div style="font-size:1.8rem;font-weight:750">
                        {value}
                    </div>
                    <div class="small-muted">{label}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("")

    c1, c2 = st.columns(2)

    with c1:

        st.metric(
            "Open Donation Offers",
            stats["open_offers"]
        )

        st.metric(
            "Open Support Requests",
            stats["open_requests"]
        )

    with c2:

        kind = st.selectbox(
            "Explore Activity",
            ["Food", "Blood"]
        )

        offers = list_offers(kind)
        requests = list_requests(kind)

        st.write(f"**{kind} Offers:** {len(offers)}")

        st.write(f"**{kind} Requests:** {len(requests)}")

        if st.button(
            "Refresh Dashboard",
            use_container_width=True
        ):
            rerun()

    st.subheader("Recent Community Activity")

    recent = []

    for row in list_offers():

        recent.append({
            "Type": "Donation Offer",
            "Category": row["category"],
            "Description": row["title"],
            "City": row["city"],
            "Status": row["status"],
            "Date": row["created_at"]
        })

    for row in list_requests():

        recent.append({
            "Type": "Support Request",
            "Category": row["category"],
            "Description": row["details"],
            "City": row["city"],
            "Status": row["status"],
            "Date": row["created_at"]
        })

    recent = sorted(
        recent,
        key=lambda x: x["Date"],
        reverse=True
    )[:12]

    if recent:

        st.dataframe(
            pd.DataFrame(recent),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No activity yet. Add a demo offer or request "
            "to populate the dashboard."
        )


# -------------------- ACCOUNT PAGE --------------------

def account_page():

    u = current_user()

    if not u:
        st.warning("Please log in first.")
        st.session_state.page = "Login"
        rerun()
        return

    st.title("👤 My Account")

    st.write(f"**Name:** {u['full_name']}")

    st.write(f"**Email:** {u['email']}")

    st.write(f"**Role:** {u['role']}")

    st.write(f"**City:** {u['city']}")

    if st.button("Log Out"):

        st.session_state.pop("user", None)

        st.session_state.page = "Home"

        rerun()


# -------------------- NAVIGATION --------------------

if "page" not in st.session_state:
    st.session_state.page = "Home"


def open_login():
    st.session_state.page = "Login"


def open_account():
    st.session_state.page = "My Account"


def log_out():
    st.session_state.pop("user", None)
    st.session_state.page = "Home"


def sync_navigation():
    st.session_state.page = st.session_state.navigation_choice


# IMPORTANT:
# Use a different key for the radio widget.
# This prevents StreamlitWidgetAlreadyInstantiatedError.

if (
    "navigation_choice" not in st.session_state
    or st.session_state.navigation_choice != st.session_state.page
):
    st.session_state.navigation_choice = st.session_state.page


with st.sidebar:

    st.markdown("## 🤝 Community Connect")

    st.caption("Community Support Platform")

    nav = [
        "Home",
        "Food",
        "Blood",
        "Dashboard",
        "Volunteer Centre",
        "Organisation Portal",
        "Login",
        "My Account"
    ]

    st.radio(
        "Navigation",
        nav,
        key="navigation_choice",
        on_change=sync_navigation
    )

    st.divider()

    if current_user():

        st.success(
            f"Signed in: {current_user()['role']}"
        )

        st.button(
            "My Account",
            use_container_width=True,
            on_click=open_account,
            key="sidebar_account_button"
        )

        st.button(
            "Log Out",
            use_container_width=True,
            on_click=log_out,
            key="sidebar_logout_button"
        )

    else:

        st.info("Browsing as guest")

        st.button(
            "Login / Create Account",
            use_container_width=True,
            on_click=open_login,
            key="sidebar_login_button"
        )


# -------------------- PAGE DISPLAY --------------------

page = st.session_state.page

if page == "Home":
    show_home()

elif page == "Food":
    food_page()

elif page == "Blood":
    blood_page()

elif page == "Dashboard":
    dashboard_page()

elif page == "Volunteer Centre":
    volunteer_page()

elif page == "Organisation Portal":
    ngo_page()

elif page == "Login":

    hero()

    st.title("Login / Create Account")

    tab1, tab2 = st.tabs([
        "Log In",
        "Create Account"
    ])

    with tab1:
        login()

    with tab2:
        signup()

elif page == "My Account":
    account_page()


st.divider()

st.caption(
    "Community Connect • Educational Prototype. "
    "For emergencies, contact local emergency services "
    "or licensed healthcare providers directly."
)
