import streamlit as st
import pandas as pd

from database import init_db, get_connection
from security import hash_password, verify_password, valid_email
from services.data import (
    create_user, get_user_by_email, create_offer, create_request,
    list_offers, list_requests, list_my_offers, update_offer_status,
    upsert_volunteer, create_organisation, list_organisations, dashboard_stats,
)

st.set_page_config(page_title="Community Connect", page_icon="🤝", layout="wide")
init_db()

# ---------------------------------------------------------------- STYLE
st.markdown("""
<style>
.stApp {background:#F4F6FC;}
.block-container {padding-top:1.2rem; max-width:1250px;}
.hero {padding:1.6rem 1.8rem; border-radius:22px; color:white; margin-bottom:1.1rem;
       background:linear-gradient(110deg,#243B7A,#5865C9 55%,#7B61B5);
       box-shadow:0 8px 24px rgba(60,80,170,.25);}
.hero h1 {font-size:2.3rem; margin:0; color:white;}
.hero p {font-size:1.05rem; margin:.35rem 0 0; opacity:.95; color:white;}
.sector {border-radius:22px; padding:1.4rem; min-height:230px; color:#182230;
         border:1px solid rgba(20,30,50,.08); transition:transform .2s;}
.sector:hover {transform:translateY(-4px);}
.food {background:linear-gradient(145deg,#E7F8EA,#C9F0D2);}
.blood {background:linear-gradient(145deg,#FFE8EA,#FFC9CE);}
.emoji {font-size:4.5rem; line-height:1.1;}
.card {background:white; border-radius:18px; padding:1.1rem 1.2rem; text-align:center;
       border:1px solid #E6E9F0; box-shadow:0 4px 14px rgba(20,30,60,.06); transition:transform .2s;}
.card:hover {transform:translateY(-4px);}
.card .num {font-size:2.3rem; font-weight:800; color:#3B5BDB; line-height:1.1;}
.card .lbl {color:#667085; font-size:.92rem;}
.badge {display:inline-block; padding:.15rem .7rem; border-radius:999px; background:#E7ECFF;
        color:#3B5BDB; font-weight:600; font-size:.82rem;}
div.stButton > button, div.stFormSubmitButton > button {border-radius:12px; min-height:2.6rem; font-weight:600;}
</style>
""", unsafe_allow_html=True)

ROLES = ["Receiver", "Donor", "Volunteer", "NGO / Blood Bank"]

# Which pages each role may open (enforced again before every page is drawn)
PAGES = {
    None:               ["Home", "Login", "Sign Up"],
    "Receiver":         ["Dashboard", "Food", "Blood", "Directory"],
    "Donor":            ["Dashboard", "Food", "Blood", "Directory"],
    "NGO / Blood Bank": ["Dashboard", "Food", "Blood", "Organisation", "Directory"],
    "Volunteer":        ["Volunteer"],          # volunteers see ONLY this page
}


# ---------------------------------------------------------------- HELPERS
def user():
    return st.session_state.get("user")


def goto(page):
    st.session_state["goto"] = page


def hero(title, text):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{text}</p></div>', unsafe_allow_html=True)


def cards(items):
    cols = st.columns(len(items))
    for col, (label, value) in zip(cols, items):
        col.markdown(f'<div class="card"><div class="num">{value}</div>'
                     f'<div class="lbl">{label}</div></div>', unsafe_allow_html=True)


def show_table(rows, cols, names):
    if not rows:
        st.info("Nothing here yet.")
        return
    df = pd.DataFrame(rows)[cols]
    df.columns = names
    st.dataframe(df, hide_index=True)


def my_volunteer_profile(uid):
    with get_connection() as c:
        row = c.execute("SELECT * FROM volunteer_profiles WHERE user_id=?", (uid,)).fetchone()
        return dict(row) if row else None


def my_organisations(uid):
    with get_connection() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM organisations WHERE user_id=? ORDER BY created_at DESC", (uid,)).fetchall()]


# ---------------------------------------------------------------- PUBLIC PAGES
def page_home():
    hero("🤝 Community Connect", "Connecting people who can help with people who need help.")
    st.markdown("### Choose how you want to participate")
    a, b = st.columns(2, gap="large")
    a.markdown('<div class="sector food"><div class="emoji">🥗🍎</div><h2>Food Support</h2>'
               '<p>Share surplus food or find food support in your community.</p></div>',
               unsafe_allow_html=True)
    b.markdown('<div class="sector blood"><div class="emoji">🩸❤️</div><h2>Blood Donation</h2>'
               '<p>Offer to donate blood or seek information about blood support.</p></div>',
               unsafe_allow_html=True)
    st.markdown("### How it works")
    c1, c2, c3 = st.columns(3)
    c1.info("**Donors** publish offers of food or willingness to donate blood.")
    c2.info("**Receivers** submit requests and browse open offers.")
    c3.info("**Volunteers & organisations** help coordinate community support.")
    st.button("Log in or create an account  →", on_click=goto, args=("Login",))
    st.caption("Community Connect is a coordination platform. It does not verify medical "
               "eligibility, blood stock, food safety or organisation identity.")


def page_login():
    hero("🔐 Welcome back", "Log in to continue.")
    with st.form("login_form"):
        email = st.text_input("Email address")
        password = st.text_input("Password", type="password")
        ok = st.form_submit_button("Log in")
    if ok:
        u = get_user_by_email(email) if email.strip() else None
        if u and verify_password(password, u["password_hash"], u["password_salt"]):
            st.session_state["user"] = {k: u[k] for k in
                                        ["id", "full_name", "email", "phone", "city", "role"]}
            goto(PAGES[u["role"]][0])
            st.rerun()
        else:
            st.error("Incorrect email or password.")
    st.button("No account? Sign up", on_click=goto, args=("Sign Up",))


def page_signup():
    hero("✨ Join Community Connect", "Create your account in a minute.")
    with st.form("signup_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Full name")
        email = c2.text_input("Email address")
        phone = c1.text_input("Phone number")
        city = c2.text_input("City")
        role = st.selectbox("Account role", ROLES)
        p1 = c1.text_input("Password (min 8 characters)", type="password")
        p2 = c2.text_input("Confirm password", type="password")
        consent = st.checkbox("I agree to use this platform responsibly and share only "
                              "information I am authorised to provide.")
        ok = st.form_submit_button("Create account")
    if not ok:
        return
    if not all([name.strip(), email.strip(), phone.strip(), city.strip(), p1, p2]):
        st.error("Please complete all fields.")
    elif not valid_email(email):
        st.error("Enter a valid email address.")
    elif len(p1) < 8:
        st.error("Password must contain at least 8 characters.")
    elif p1 != p2:
        st.error("Passwords do not match.")
    elif not consent:
        st.error("Please accept the responsible-use statement.")
    elif get_user_by_email(email):
        st.error("An account with this email already exists.")
    else:
        h, s = hash_password(p1)
        create_user(name.strip(), email.strip(), phone.strip(), city.strip(), role, h, s)
        st.success("Account created! Please log in.")
        st.balloons()


# ---------------------------------------------------------------- DASHBOARD
def page_dashboard():
    u = user()
    hero(f"👋 Hello, {u['full_name']}", f"Signed in as <b>{u['role']}</b> · {u['city']}")
    s = dashboard_stats()
    mine = dashboard_stats(u["id"])

    st.markdown("### 🌍 Community at a glance")
    cards([("Open offers", s["open_offers"]), ("Open requests", s["open_requests"]),
           ("Food offers", s["food_offers"]), ("Blood offers", s["blood_offers"]),
           ("Food requests", s["food_requests"]), ("Blood requests", s["blood_requests"])])

    st.markdown("### 🙋 Your activity")
    cards([("Your offers", mine["my_offers"]), ("Your requests", mine["my_requests"])])

    st.markdown("### 📊 Explore")
    t1, t2, t3 = st.tabs(["Chart", "Offers", "Requests"])
    with t1:
        df = pd.DataFrame({"Offers": [s["food_offers"], s["blood_offers"]],
                           "Requests": [s["food_requests"], s["blood_requests"]]},
                          index=["Food", "Blood"])
        st.bar_chart(df)
    with t2:
        f1, f2 = st.columns(2)
        cat = f1.selectbox("Category", ["All", "Food", "Blood"], key="d_o_cat")
        city = f2.text_input("City contains", key="d_o_city")
        rows = list_offers(None if cat == "All" else cat, city.strip() or None)
        show_table(rows, ["category", "title", "quantity", "city", "donor_name", "created_at"],
                   ["Type", "Title", "Quantity", "City", "Donor", "Posted"])
    with t3:
        f1, f2 = st.columns(2)
        cat = f1.selectbox("Category", ["All", "Food", "Blood"], key="d_r_cat")
        city = f2.text_input("City contains", key="d_r_city")
        rows = [r for r in list_requests(None if cat == "All" else cat, city.strip() or None)
                if r["status"] == "Open"]
        show_table(rows, ["category", "details", "quantity", "city", "urgency", "requester_name"],
                   ["Type", "Details", "Quantity", "City", "Urgency", "Requester"])


# ---------------------------------------------------------------- FOOD / BLOOD
def page_category(cat):
    u = user()
    role = u["role"]
    icon = "🥗" if cat == "Food" else "🩸"
    hero(f"{icon} {cat} {'Support' if cat == 'Food' else 'Donation'}",
         "Share or request help — responsibly and safely.")
    if cat == "Blood":
        st.warning("Blood listings show willingness to be contacted, not confirmed stock or "
                   "eligibility. Always coordinate with a licensed blood bank or hospital.")

    tabs = []
    if role == "Donor":
        tabs = ["Post an offer", "Browse requests", "My offers"]
    elif role == "Receiver":
        tabs = ["Request help", "Browse offers", "My requests"]
    else:
        tabs = ["Browse offers", "Browse requests"]
    objs = st.tabs(tabs)

    for name, tab in zip(tabs, objs):
        with tab:
            if name == "Post an offer":
                with st.form(f"offer_{cat}", clear_on_submit=True):
                    title = st.text_input("Title", placeholder="e.g. Cooked meals for 20 people"
                                          if cat == "Food" else "e.g. O+ donor, available weekends")
                    details = st.text_area("Details")
                    c1, c2, c3 = st.columns(3)
                    qty = c1.text_input("Quantity", placeholder="e.g. 20 meals" if cat == "Food"
                                        else "e.g. 1 donation")
                    city = c2.text_input("City", value=u["city"])
                    phone = c3.text_input("Contact phone", value=u["phone"])
                    ok = st.form_submit_button("Publish offer")
                if ok:
                    if all([title.strip(), details.strip(), qty.strip(), city.strip(), phone.strip()]):
                        create_offer(u["id"], cat, title.strip(), details.strip(),
                                     qty.strip(), city.strip(), phone.strip())
                        st.success("Offer published!")
                    else:
                        st.error("Please fill every field.")

            elif name == "Request help":
                with st.form(f"req_{cat}", clear_on_submit=True):
                    details = st.text_area("What do you need?")
                    c1, c2 = st.columns(2)
                    qty = c1.text_input("Quantity needed")
                    urgency = c2.selectbox("Urgency", ["Normal", "Urgent", "Critical"])
                    c3, c4 = st.columns(2)
                    city = c3.text_input("City", value=u["city"])
                    phone = c4.text_input("Contact phone", value=u["phone"])
                    ok = st.form_submit_button("Submit request")
                if ok:
                    if all([details.strip(), qty.strip(), city.strip(), phone.strip()]):
                        create_request(u["id"], cat, details.strip(), qty.strip(),
                                       city.strip(), phone.strip(), urgency)
                        st.success("Request submitted!")
                    else:
                        st.error("Please fill every field.")

            elif name == "Browse offers":
                city = st.text_input("Filter by city", key=f"bo_{cat}")
                show_table(list_offers(cat, city.strip() or None),
                           ["title", "details", "quantity", "city", "donor_name", "contact_phone"],
                           ["Title", "Details", "Quantity", "City", "Donor", "Phone"])

            elif name == "Browse requests":
                city = st.text_input("Filter by city", key=f"br_{cat}")
                rows = [r for r in list_requests(cat, city.strip() or None) if r["status"] == "Open"]
                show_table(rows, ["details", "quantity", "urgency", "city", "requester_name",
                                  "contact_phone"],
                           ["Details", "Quantity", "Urgency", "City", "Requester", "Phone"])

            elif name == "My requests":
                show_table(list_requests(cat, None, u["id"]),
                           ["details", "quantity", "urgency", "city", "status", "created_at"],
                           ["Details", "Quantity", "Urgency", "City", "Status", "Posted"])

            elif name == "My offers":
                offers = [o for o in list_my_offers(u["id"]) if o["category"] == cat]
                if not offers:
                    st.info("You have no offers yet.")
                for o in offers:
                    with st.expander(f"{o['title']}  ·  {o['status']}"):
                        st.write(o["details"])
                        st.caption(f"{o['quantity']} · {o['city']} · {o['created_at']}")
                        opts = ["Open", "Matched", "Closed"]
                        new = st.selectbox("Status", opts, index=opts.index(o["status"]),
                                           key=f"st_{o['id']}")
                        if st.button("Update status", key=f"bt_{o['id']}"):
                            update_offer_status(o["id"], u["id"], new)
                            st.rerun()


# ---------------------------------------------------------------- ORGANISATION / DIRECTORY
def page_organisation():
    u = user()
    hero("🏥 Organisation Profile", "Register your NGO or blood bank (verification pending).")
    with st.form("org_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Organisation name")
        otype = c2.selectbox("Type", ["NGO", "Blood Bank", "Hospital", "Food Bank", "Other"])
        address = st.text_input("Address")
        c3, c4, c5 = st.columns(3)
        city = c3.text_input("City", value=u["city"])
        phone = c4.text_input("Public phone", value=u["phone"])
        web = c5.text_input("Website (optional)")
        ok = st.form_submit_button("Submit profile")
    if ok:
        if all([name.strip(), address.strip(), city.strip(), phone.strip()]):
            create_organisation(u["id"], name.strip(), otype, address.strip(),
                                city.strip(), phone.strip(), web.strip())
            st.success("Profile submitted. Status: Pending verification.")
        else:
            st.error("Please complete all required fields.")
    st.markdown("### Your submissions")
    show_table(my_organisations(u["id"]),
               ["organisation_name", "organisation_type", "city", "verification_status"],
               ["Name", "Type", "City", "Status"])


def page_directory():
    hero("📒 Organisation Directory", "NGOs and blood banks registered on the platform.")
    st.caption("Profiles are self-reported and not independently verified.")
    show_table(list_organisations(),
               ["organisation_name", "organisation_type", "city", "public_phone",
                "verification_status"],
               ["Name", "Type", "City", "Phone", "Status"])


# ---------------------------------------------------------------- VOLUNTEER (only page volunteers see)
def page_volunteer():
    u = user()
    hero(f"🙌 Volunteer Space — {u['full_name']}",
         "Tell the community when and where you can help.")
    prof = my_volunteer_profile(u["id"])
    if prof:
        cards([("Availability", prof["availability"]), ("Service area", prof["service_area"]),
               ("Last updated", prof["updated_at"][:10])])
        st.write("")
    else:
        st.info("You haven't saved your availability yet.")

    avail_opts = ["Weekdays", "Weekends", "Evenings", "Anytime", "Emergency only"]
    cur = prof["availability"] if prof and prof["availability"] in avail_opts else "Weekends"
    with st.form("vol_form"):
        availability = st.selectbox("Availability", avail_opts, index=avail_opts.index(cur))
        area = st.text_input("Service area", value=prof["service_area"] if prof else u["city"])
        skills = st.text_area("Skills (e.g. driving, packing, first aid)",
                              value=prof["skills"] if prof else "")
        ok = st.form_submit_button("Save availability")
    if ok:
        if area.strip():
            upsert_volunteer(u["id"], availability, area.strip(), skills.strip())
            st.success("Saved! Thank you for volunteering. 💙")
        else:
            st.error("Please enter your service area.")


# ---------------------------------------------------------------- MAIN
def main():
    u = user()
    role = u["role"] if u else None
    allowed = PAGES[role]

    # sidebar
    st.sidebar.markdown("## 🤝 Community Connect")
    if u:
        st.sidebar.markdown(f"**{u['full_name']}**")
        st.sidebar.markdown(f'<span class="badge">{u["role"]}</span>', unsafe_allow_html=True)
        st.sidebar.write("")

    # apply pending navigation BEFORE the radio is created
    target = st.session_state.pop("goto", None)
    if target in allowed:
        st.session_state["nav"] = target
    if st.session_state.get("nav") not in allowed:
        st.session_state["nav"] = allowed[0]

    if len(allowed) > 1:
        page = st.sidebar.radio("Menu", allowed, key="nav")
    else:
        page = allowed[0]
        st.sidebar.caption("Volunteer access: your volunteer page only.")

    if u and st.sidebar.button("Log out"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

    # final server-side access check
    if page not in allowed:
        st.error("You do not have access to this page.")
        return

    if page == "Home":
        page_home()
    elif page == "Login":
        page_login()
    elif page == "Sign Up":
        page_signup()
    elif page == "Dashboard":
        page_dashboard()
    elif page == "Food":
        page_category("Food")
    elif page == "Blood":
        page_category("Blood")
    elif page == "Organisation":
        page_organisation()
    elif page == "Directory":
        page_directory()
    elif page == "Volunteer":
        page_volunteer()


main()