from database import get_connection

def create_user(full_name, email, phone, city, role, password_hash, password_salt):
    with get_connection() as c:
        c.execute("""INSERT INTO users(full_name,email,phone,city,role,password_hash,password_salt)
                     VALUES(?,?,?,?,?,?,?)""",
                  (full_name, email.lower().strip(), phone, city, role, password_hash, password_salt))

def get_user_by_email(email):
    with get_connection() as c:
        row = c.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),)).fetchone()
        return dict(row) if row else None

def create_offer(user_id, category, title, details, quantity, city, phone):
    with get_connection() as c:
        c.execute("""INSERT INTO offers(user_id,category,title,details,quantity,city,contact_phone)
                     VALUES(?,?,?,?,?,?,?)""",
                  (user_id, category, title, details, quantity, city, phone))

def create_request(user_id, category, details, quantity, city, phone, urgency):
    with get_connection() as c:
        c.execute("""INSERT INTO requests(user_id,category,details,quantity,city,contact_phone,urgency)
                     VALUES(?,?,?,?,?,?,?)""",
                  (user_id, category, details, quantity, city, phone, urgency))

def list_offers(category=None, city=None):
    sql = """SELECT o.*, u.full_name AS donor_name FROM offers o
             JOIN users u ON u.id=o.user_id WHERE o.status='Open'"""
    params = []
    if category:
        sql += " AND o.category=?"; params.append(category)
    if city:
        sql += " AND lower(o.city) LIKE lower(?)"; params.append(f"%{city}%")
    sql += " ORDER BY o.created_at DESC"
    with get_connection() as c:
        return [dict(x) for x in c.execute(sql, params).fetchall()]

def list_requests(category=None, city=None, user_id=None):
    sql = """SELECT r.*, u.full_name AS requester_name FROM requests r
             JOIN users u ON u.id=r.user_id WHERE 1=1"""
    params = []
    if category:
        sql += " AND r.category=?"; params.append(category)
    if city:
        sql += " AND lower(r.city) LIKE lower(?)"; params.append(f"%{city}%")
    if user_id:
        sql += " AND r.user_id=?"; params.append(user_id)
    sql += " ORDER BY r.created_at DESC"
    with get_connection() as c:
        return [dict(x) for x in c.execute(sql, params).fetchall()]

def list_my_offers(user_id):
    with get_connection() as c:
        return [dict(x) for x in c.execute(
            "SELECT * FROM offers WHERE user_id=? ORDER BY created_at DESC", (user_id,)).fetchall()]

def update_offer_status(offer_id, user_id, status):
    with get_connection() as c:
        c.execute("UPDATE offers SET status=? WHERE id=? AND user_id=?", (status, offer_id, user_id))

def upsert_volunteer(user_id, availability, area, skills):
    with get_connection() as c:
        c.execute("""INSERT INTO volunteer_profiles(user_id,availability,service_area,skills)
                     VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET
                     availability=excluded.availability, service_area=excluded.service_area,
                     skills=excluded.skills, updated_at=CURRENT_TIMESTAMP""",
                  (user_id, availability, area, skills))

def create_organisation(user_id, name, org_type, address, city, phone, website):
    with get_connection() as c:
        c.execute("""INSERT INTO organisations(user_id,organisation_name,organisation_type,address,city,
                     public_phone,website) VALUES(?,?,?,?,?,?,?)""",
                  (user_id, name, org_type, address, city, phone, website))

def list_organisations():
    with get_connection() as c:
        return [dict(x) for x in c.execute(
            "SELECT * FROM organisations ORDER BY created_at DESC").fetchall()]

def dashboard_stats(user_id=None):
    with get_connection() as c:
        def count(table, where="", params=()):
            return c.execute(f"SELECT COUNT(*) FROM {table} {where}", params).fetchone()[0]
        if user_id:
            return {
                "my_offers": count("offers", "WHERE user_id=?", (user_id,)),
                "my_requests": count("requests", "WHERE user_id=?", (user_id,)),
                "open_offers": count("offers", "WHERE status='Open'"),
                "open_requests": count("requests", "WHERE status='Open'")
            }
        return {
            "food_offers": count("offers", "WHERE category='Food'"),
            "blood_offers": count("offers", "WHERE category='Blood'"),
            "food_requests": count("requests", "WHERE category='Food'"),
            "blood_requests": count("requests", "WHERE category='Blood'"),
            "open_offers": count("offers", "WHERE status='Open'"),
            "open_requests": count("requests", "WHERE status='Open'")
        }
