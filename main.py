import csv
from datetime import datetime
import json
from pathlib import Path
import random
import textwrap
from PIL import Image, ImageDraw, ImageOps
import streamlit as st

try:
    import gspread
except ImportError:
    gspread = None

st.set_page_config(page_title="Mamre Ca-Faith-Eria POS", layout="wide")

# --- Permanent Storage Paths (anchored to main.py's folder) ---
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "mamre_pos_data.json"
IMAGES_DIR = BASE_DIR / "product_images"
LOGO_FILE = BASE_DIR / "logo.png"
GCASH_QR_FILE = BASE_DIR / "gcash_qr.png"
TRANSACTIONS_FILE = BASE_DIR / "transactions.csv"
CREDS_FILE = BASE_DIR / "google_credentials.json"
IMAGES_DIR.mkdir(exist_ok=True)

CSV_COLUMNS = [
    "order_ref",
    "timestamp",
    "date",
    "payment_method",
    "items_summary",
    "total_items",
    "total_amount",
    "amount_tendered",
    "change_given",
    "items_json",
]

CATEGORY_COLORS = {
    "Coffee-Based": "#6F4E37",
    "Non-Coffee": "#7B3F00",
    "Sodas": "#2B6CB0",
    "Tea-Based": "#8B5A2B",
    "Matcha-Based": "#4F7942",
    "Frappe": "#5C4033",
    "Drinks": "#3B5998",
    "Add Ons": "#555555",
    "Appetizers": "#A0522D",
    "Rice Meals": "#8B4513",
    "All Day Breakfast": "#9C661F",
    "Pasta | Noodles": "#B85D43",
    "Waffles": "#C68B59",
    "Burgers": "#7A3E1D",
    "Student Meals": "#4A5568",
}

DEFAULT_MENU = [
    # --- DRINKS MENU ---
    ("Cafe Latte", 140.00, "Coffee-Based"),
    ("Capuccino", 145.00, "Coffee-Based"),
    ("Hazelnut Latte", 160.00, "Coffee-Based"),
    ("Caramel Macchiato", 160.00, "Coffee-Based"),
    ("Americano", 120.00, "Coffee-Based"),
    ("Cafe Mocha", 150.00, "Coffee-Based"),
    ("Salted Caramel Latte", 175.00, "Coffee-Based"),
    ("Vanilla Latte", 160.00, "Coffee-Based"),
    ("Spanish Latte", 160.00, "Coffee-Based"),
    ("Coffee Jelly Latte", 175.00, "Coffee-Based"),
    ("Sea Salt Latte", 175.00, "Coffee-Based"),
    ("White Chocolate Mocha", 195.00, "Coffee-Based"),
    ("Lotus Biscoff Latte", 210.00, "Coffee-Based"),
    ("Cinnamon Mocha", 175.00, "Coffee-Based"),
    ("Chocolate Latte", 160.00, "Non-Coffee"),
    ("Strawberry Oreo Cake", 185.00, "Non-Coffee"),
    ("Blueberry Oreo Cake", 185.00, "Non-Coffee"),
    ("Choco Berry Latte", 170.00, "Non-Coffee"),
    ("Strawberry Milk", 160.00, "Non-Coffee"),
    ("Biscoff Oreo Cake", 210.00, "Non-Coffee"),
    ("Strawberry Cloud", 160.00, "Sodas"),
    ("Blueberry Cloud", 160.00, "Sodas"),
    ("Green Apple (With Nata de Coco)", 160.00, "Sodas"),
    ("Strawberry Tea", 160.00, "Tea-Based"),
    ("Blueberry Tea", 160.00, "Tea-Based"),
    ("Blue Pea Tea", 120.00, "Tea-Based"),
    ("Matcha Latte", 150.00, "Matcha-Based"),
    ("Matcha Vanilla Float", 170.00, "Matcha-Based"),
    ("Vanilla & Cream Matcha", 195.00, "Matcha-Based"),
    ("Dirty Matcha", 175.00, "Matcha-Based"),
    ("Butterscotch Matcha Frappe", 185.00, "Matcha-Based"),
    ("Berry Matcha", 175.00, "Matcha-Based"),
    ("Matcha Frappe", 185.00, "Matcha-Based"),
    ("Seasalt Matcha", 175.00, "Matcha-Based"),
    ("Cocoa Matcha Latte", 175.00, "Matcha-Based"),
    ("Roasted Matcha", 175.00, "Matcha-Based"),
    ("Matcha Oreo Cake", 195.00, "Matcha-Based"),
    ("Salted Caramel Frappe", 175.00, "Frappe"),
    ("Caramel & Cream Jelly Frappe", 175.00, "Frappe"),
    ("White Chocolate Frappe", 185.00, "Frappe"),
    ("Cookies & Cream Frappe", 175.00, "Frappe"),
    ("Strawberry & Cream Frappe", 170.00, "Frappe"),
    ("Blueberry & Cream Frappe", 170.00, "Frappe"),
    ("Strawberry Cocoa Frappe", 175.00, "Frappe"),
    ("Choco Chip Frappe", 185.00, "Frappe"),
    ("Lotus Biscoff Frappe", 220.00, "Frappe"),
    ("Triple Mocha Frappuccino", 220.00, "Frappe"),
    ("Nutella Frappe", 210.00, "Frappe"),
    ("Coke", 75.00, "Drinks"),
    ("Sprite", 75.00, "Drinks"),
    ("Royal", 75.00, "Drinks"),
    ("Pineapple Juice", 75.00, "Drinks"),
    ("Espresso Shot", 50.00, "Add Ons"),
    ("Vanilla Ice Cream", 50.00, "Add Ons"),
    ("Whipped Cream", 50.00, "Add Ons"),
    ("Coffee Jelly", 40.00, "Add Ons"),
    ("Sauce / Syrup", 30.00, "Add Ons"),
    ("Nata De Coco", 40.00, "Add Ons"),
    # --- FOOD MENU ---
    ("Beef Nachos", 290.00, "Appetizers"),
    ("Cheezy Nachos", 270.00, "Appetizers"),
    ("Plain Fries", 170.00, "Appetizers"),
    ("Cheezy Fries", 230.00, "Appetizers"),
    ("Chocolate Caramel Fries", 230.00, "Appetizers"),
    ("Fish and Chips", 240.00, "Appetizers"),
    ("Mojos", 210.00, "Appetizers"),
    ("Chicken Fingers with Fries", 240.00, "Appetizers"),
    ("Chicken Wings with Mojos", 370.00, "Appetizers"),
    ("Chicken (Leg and Thigh)", 320.00, "Appetizers"),
    ("Mamre Special Burger Steak", 320.00, "Rice Meals"),
    ("Fish Fillet", 250.00, "Rice Meals"),
    ("Pork Sisig", 250.00, "Rice Meals"),
    ("Pork Tonkatsu", 290.00, "Rice Meals"),
    ("Cordon Bleu", 250.00, "Rice Meals"),
    ("Longganisa de Tuguegarao", 170.00, "All Day Breakfast"),
    ("Tapsilog", 180.00, "All Day Breakfast"),
    ("Hamsilog", 150.00, "All Day Breakfast"),
    ("Sausage Silog", 150.00, "All Day Breakfast"),
    ("Corn Silog", 150.00, "All Day Breakfast"),
    ("Tocilog", 150.00, "All Day Breakfast"),
    ("Pansit Batil-Patung", 240.00, "Pasta | Noodles"),
    ("Pansit Batil-Patung Overload", 340.00, "Pasta | Noodles"),
    ("Carbonara", 240.00, "Pasta | Noodles"),
    ("Salted Egg Pasta", 240.00, "Pasta | Noodles"),
    ("Baked Mac", 220.00, "Pasta | Noodles"),
    ("Mac and Cheese with Honey", 220.00, "Pasta | Noodles"),
    ("Strawberries and Cream Waffle", 145.00, "Waffles"),
    ("Blueberries and Cream Waffle", 145.00, "Waffles"),
    ("Choco Banana Waffle", 145.00, "Waffles"),
    ("Premium Cheezy Burger", 210.00, "Burgers"),
    ("Cheezy Bacon with Mushroom", 240.00, "Burgers"),
    ("Chicken Burger", 210.00, "Burgers"),
    ("Classic Burger", 210.00, "Burgers"),
    ("Black Pepper BBQ Burger", 210.00, "Burgers"),
    ("Clubhouse Sandwich", 210.00, "Burgers"),
    ("Burger Add-on Fries", 30.00, "Burgers"),
    ("Sausage Sandwich with Fries", 220.00, "Burgers"),
    ("Student Meal: Sisig Rice", 150.00, "Student Meals"),
    ("Student Meal: Fish Fillet", 150.00, "Student Meals"),
    ("Student Meal: Chicken Popcorn", 150.00, "Student Meals"),
    ("Student Meal: Cordon Bleu", 150.00, "Student Meals"),
    ("Student Meal: Sweet and Sour Chicken", 150.00, "Student Meals"),
    ("Student Meal: Sweet and Sour Fish", 150.00, "Student Meals"),
    ("Student Meal: Sweet and Sour Pork", 150.00, "Student Meals"),
    ("Student Meal Add-on: Omelette", 40.00, "Student Meals"),
]


# --- Google Sheets Helpers ---
def get_service_account_email() -> str:
    if not CREDS_FILE.exists():
        return ""
    try:
        creds = json.loads(CREDS_FILE.read_text(encoding="utf-8"))
        return creds.get("client_email", "")
    except (json.JSONDecodeError, OSError):
        return ""


def open_gsheet_worksheet(sheet_url: str):
    if gspread is None:
        raise RuntimeError("gspread is not installed. Run: pip install gspread google-auth")
    if not CREDS_FILE.exists():
        raise FileNotFoundError("google_credentials.json not found in app folder.")
    target = sheet_url.strip()
    if not target:
        raise ValueError("Google Sheet URL or ID is empty.")

    gc = gspread.service_account(filename=str(CREDS_FILE))
    if target.startswith("http"):
        sh = gc.open_by_url(target)
    else:
        sh = gc.open_by_key(target)
    ws = sh.sheet1

    if not ws.row_values(1):
        ws.append_row(CSV_COLUMNS, value_input_option="USER_ENTERED")
    return ws


def append_row_to_gsheet(row_dict: dict, sheet_url: str) -> tuple[bool, str]:
    if not sheet_url.strip():
        return False, "Google Sheet URL not set (saved locally only)."
    try:
        ws = open_gsheet_worksheet(sheet_url)
        values = [
            row_dict["order_ref"],
            row_dict["timestamp"],
            row_dict["date"],
            row_dict["payment_method"],
            row_dict["items_summary"],
            int(row_dict["total_items"]),
            float(row_dict["total_amount"]),
            float(row_dict["amount_tendered"]),
            float(row_dict["change_given"]),
            row_dict["items_json"],
        ]
        ws.append_row(values, value_input_option="USER_ENTERED")
        return True, "Synced to Google Sheets."
    except Exception as exc:
        return False, f"Saved locally, but Google Sheets sync failed: {exc}"


def sync_unsynced_csv_rows(sheet_url: str) -> tuple[bool, str]:
    if not TRANSACTIONS_FILE.exists() or TRANSACTIONS_FILE.stat().st_size == 0:
        return True, "No local transactions to sync."
    try:
        ws = open_gsheet_worksheet(sheet_url)
        existing_refs = set(ws.col_values(1)[1:])

        rows_to_push = []
        with TRANSACTIONS_FILE.open("r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("order_ref") and row["order_ref"] not in existing_refs:
                    rows_to_push.append(
                        [
                            row["order_ref"],
                            row["timestamp"],
                            row["date"],
                            row["payment_method"],
                            row["items_summary"],
                            int(float(row["total_items"])),
                            float(row["total_amount"]),
                            float(row["amount_tendered"]),
                            float(row["change_given"]),
                            row["items_json"],
                        ]
                    )

        if not rows_to_push:
            return True, "All local orders are already synced with Google Sheets."

        ws.append_rows(rows_to_push, value_input_option="USER_ENTERED")
        return True, f"Synced {len(rows_to_push)} pending order(s) to Google Sheets."
    except Exception as exc:
        return False, f"Sync failed: {exc}"


# --- Logo, Image & Storage Helpers ---
def get_store_logo() -> Image.Image:
    if LOGO_FILE.exists():
        try:
            with Image.open(LOGO_FILE) as img:
                return img.convert("RGBA")
        except OSError:
            pass

    img = Image.new("RGB", (320, 320), color="#FFFFFF")
    draw = ImageDraw.Draw(img)
    brand_brown = "#8B4513"

    draw.arc([35, 30, 285, 250], start=195, end=345, fill=brand_brown, width=4)
    draw.arc([43, 38, 277, 242], start=195, end=345, fill=brand_brown, width=2)
    draw.arc([45, 70, 275, 290], start=25, end=155, fill=brand_brown, width=4)
    draw.arc([53, 78, 267, 282], start=25, end=155, fill=brand_brown, width=2)

    lines = [
        ("CA - FAITH - ERIA", 62),
        ("MAMRE", 142),
        ("EST 2024", 198),
        ("MATTHEW 6:33", 252),
    ]
    for text, y_pos in lines:
        bbox = draw.textbbox((0, 0), text)
        w = bbox[2] - bbox[0]
        color = brand_brown if text == "MAMRE" else "#1A1A1A"
        draw.text(((320 - w) / 2, y_pos), text, fill=color)

    return img


def get_gcash_qr() -> Image.Image | None:
    if GCASH_QR_FILE.exists():
        try:
            with Image.open(GCASH_QR_FILE) as img:
                return img.convert("RGB")
        except OSError:
            pass
    return None


def make_placeholder(label: str, bg_color: str) -> Image.Image:
    img = Image.new("RGB", (320, 220), color=bg_color)
    draw = ImageDraw.Draw(img)
    wrapped = textwrap.fill(label.upper(), width=18)
    bbox = draw.multiline_textbbox((0, 0), wrapped, align="center")
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.multiline_text(
        ((320 - w) / 2, (220 - h) / 2),
        wrapped,
        fill="white",
        align="center",
    )
    return img


def format_product_image(uploaded_file) -> Image.Image:
    img = Image.open(uploaded_file).convert("RGB")
    resampling = getattr(Image, "Resampling", Image).LANCZOS
    return ImageOps.fit(img, (320, 220), method=resampling)


def save_product_image(item_id: str, img: Image.Image) -> str:
    filename = f"{item_id}.png"
    img.save(IMAGES_DIR / filename, format="PNG")
    return filename


def load_product_image(filename: str, fallback_label: str, category: str) -> Image.Image:
    img_path = IMAGES_DIR / filename
    if img_path.exists():
        try:
            with Image.open(img_path) as img:
                return img.convert("RGB")
        except OSError:
            pass
    bg_color = CATEGORY_COLORS.get(category, "#6F4E37")
    fallback = make_placeholder(fallback_label, bg_color)
    fallback.save(img_path, format="PNG")
    return fallback


def save_data(data: dict) -> None:
    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def build_default_data() -> dict:
    products = {}
    for idx, (name, price, category) in enumerate(DEFAULT_MENU, start=1):
        item_id = f"mamre_{idx:03d}"
        bg_color = CATEGORY_COLORS.get(category, "#6F4E37")
        img = make_placeholder(name, bg_color)
        filename = save_product_image(item_id, img)
        products[item_id] = {
            "name": name,
            "price": price,
            "category": category,
            "image_file": filename,
        }

    initial_data = {
        "settings": {
            "merchant_name": "Mamre Ca-Faith-Eria",
            "account_id": "0917-000-0000",
            "currency": "₱",
            "google_sheet_url": "",
        },
        "products": products,
    }
    save_data(initial_data)
    return initial_data


def load_or_init_data() -> dict:
    if DATA_FILE.exists():
        try:
            loaded = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            if "settings" in loaded and "products" in loaded:
                loaded["settings"].setdefault("google_sheet_url", "")
                for item in loaded["products"].values():
                    item.setdefault("category", "General")
                return loaded
        except (json.JSONDecodeError, OSError):
            pass
    return build_default_data()


def log_transaction(
    order_ref: str,
    payment_method: str,
    cart: dict,
    products_catalog: dict,
    total_amount: float,
    amount_tendered: float,
    change_given: float,
    sheet_url: str,
) -> tuple[bool, str]:
    """Saves completed order locally to transactions.csv and syncs to Google Sheets."""
    now = datetime.now()
    line_items = []
    total_qty = 0

    for item_id, qty in cart.items():
        if item_id not in products_catalog:
            continue
        item = products_catalog[item_id]
        subtotal = round(item["price"] * qty, 2)
        total_qty += qty
        line_items.append(
            {
                "name": item["name"],
                "category": item.get("category", "General"),
                "qty": qty,
                "price": round(item["price"], 2),
                "subtotal": subtotal,
            }
        )

    items_summary = "; ".join(f"{x['qty']}x {x['name']}" for x in line_items)
    row_dict = {
        "order_ref": order_ref,
        "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
        "date": now.strftime("%Y-%m-%d"),
        "payment_method": payment_method,
        "items_summary": items_summary,
        "total_items": total_qty,
        "total_amount": f"{total_amount:.2f}",
        "amount_tendered": f"{amount_tendered:.2f}",
        "change_given": f"{change_given:.2f}",
        "items_json": json.dumps(line_items),
    }

    file_exists = TRANSACTIONS_FILE.exists() and TRANSACTIONS_FILE.stat().st_size > 0
    with TRANSACTIONS_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row_dict)

    return append_row_to_gsheet(row_dict, sheet_url)


# --- Session State Initialization ---
if "pos_data" not in st.session_state:
    st.session_state.pos_data = load_or_init_data()

if "cart" not in st.session_state:
    st.session_state.cart = {}

if "show_qr" not in st.session_state:
    st.session_state.show_qr = False

if "order_ref" not in st.session_state:
    st.session_state.order_ref = f"ORD-{random.randint(1000, 9999)}"

if "last_saved_msg" not in st.session_state:
    st.session_state.last_saved_msg = ""

if "last_sync_ok" not in st.session_state:
    st.session_state.last_sync_ok = True

products = st.session_state.pos_data["products"]
settings = st.session_state.pos_data["settings"]


# --- Callbacks ---
def sync_settings():
    st.session_state.pos_data["settings"] = {
        "merchant_name": st.session_state.input_merchant,
        "account_id": st.session_state.input_account,
        "currency": st.session_state.input_currency,
        "google_sheet_url": st.session_state.input_gsheet_url.strip(),
    }
    save_data(st.session_state.pos_data)


def add_qty(item_id: str):
    st.session_state.cart[item_id] = st.session_state.cart.get(item_id, 0) + 1
    st.session_state.show_qr = False
    st.session_state.last_saved_msg = ""


def sub_qty(item_id: str):
    if item_id in st.session_state.cart:
        if st.session_state.cart[item_id] > 1:
            st.session_state.cart[item_id] -= 1
        else:
            del st.session_state.cart[item_id]
    st.session_state.show_qr = False


def remove_item(item_id: str):
    st.session_state.cart.pop(item_id, None)
    st.session_state.show_qr = False


def reset_order():
    st.session_state.cart = {}
    st.session_state.show_qr = False
    st.session_state.order_ref = f"ORD-{random.randint(1000, 9999)}"


# --- Branded Header ---
header_logo_col, header_title_col = st.columns([1, 7], vertical_alignment="center")
with header_logo_col:
    st.image(get_store_logo(), width=110)
with header_title_col:
    st.title(f"{settings['merchant_name']} — Point of Sale")
    st.caption("Made with Faith, Served with Love • Est. 2024")

with st.expander("Google Sheets Sync, GCash QR & Store Settings (Auto-Saved)", expanded=False):
    col_s1, col_s2, col_s3 = st.columns(3)
    merchant_name = col_s1.text_input(
        "GCash Account Name",
        value=settings["merchant_name"],
        key="input_merchant",
        on_change=sync_settings,
    )
    account_id = col_s2.text_input(
        "GCash Mobile Number",
        value=settings["account_id"],
        key="input_account",
        on_change=sync_settings,
    )
    currency = col_s3.text_input(
        "Currency Symbol",
        value=settings["currency"],
        key="input_currency",
        on_change=sync_settings,
    )

    st.divider()
    st.markdown("**Google Sheets Auto-Sync**")
    sheet_url = st.text_input(
        "Google Sheet URL (or Spreadsheet ID)",
        value=settings.get("google_sheet_url", ""),
        placeholder="https://docs.google.com/spreadsheets/d/...",
        key="input_gsheet_url",
        on_change=sync_settings,
    )

    sa_email = get_service_account_email()
    if sa_email:
        st.caption(f"Service Account Found — Share your Google Sheet as Editor with: `{sa_email}`")
    else:
        st.warning(f"Credentials file missing: place `google_credentials.json` in `{BASE_DIR}`")

    gs_btn1, gs_btn2 = st.columns(2)
    if gs_btn1.button("Test Google Sheets Connection", use_container_width=True):
        try:
            ws = open_gsheet_worksheet(sheet_url)
            st.success(f"Connected to spreadsheet: {ws.spreadsheet.title} (Tab: {ws.title})")
        except Exception as exc:
            st.error(f"Connection failed: {exc}")

    if gs_btn2.button("Sync Pending Local Orders Now", use_container_width=True):
        ok, msg = sync_unsynced_csv_rows(sheet_url)
        if ok:
            st.success(msg)
        else:
            st.error(msg)

    st.divider()
    up_col1, up_col2 = st.columns(2)
    with up_col1:
        gcash_upload = st.file_uploader(
            "Upload Official GCash QR Screenshot (saves permanently)",
            type=["png", "jpg", "jpeg"],
            key="gcash_qr_uploader",
        )
        if gcash_upload is not None:
            if st.button("Save GCash QR", type="primary"):
                Image.open(gcash_upload).convert("RGB").save(
                    GCASH_QR_FILE, format="PNG"
                )
                st.success("GCash QR saved permanently.")
                st.rerun()

    with up_col2:
        logo_upload = st.file_uploader(
            "Upload Store Logo (saves permanently as logo.png)",
            type=["png", "jpg", "jpeg"],
            key="store_logo_uploader",
        )
        if logo_upload is not None:
            if st.button("Save Store Logo"):
                Image.open(logo_upload).convert("RGBA").save(
                    LOGO_FILE, format="PNG"
                )
                st.success("Logo saved permanently.")
                st.rerun()

tab_pos, tab_manage = st.tabs(["POS Register", "Manage Items & Pictures"])

# ==========================================
# TAB 1: POS REGISTER
# ==========================================
with tab_pos:
    left_col, right_col = st.columns([2, 1], gap="large")

    # --- Product Grid ---
    with left_col:
        st.subheader("Menu Items")

        all_categories = ["All"] + list(
            dict.fromkeys(
                [item.get("category", "General") for item in products.values()]
            )
        )
        filter_col1, filter_col2 = st.columns([1, 1])
        selected_category = filter_col1.selectbox(
            "Filter by Category", options=all_categories
        )
        search_query = filter_col2.text_input(
            "Search Menu", placeholder="Type item name..."
        ).strip().lower()

        filtered_items = [
            (item_id, item)
            for item_id, item in products.items()
            if (
                selected_category == "All"
                or item.get("category") == selected_category
            )
            and (not search_query or search_query in item["name"].lower())
        ]

        if not filtered_items:
            st.info("No matching items found.")
        else:
            cols_per_row = 3
            for i in range(0, len(filtered_items), cols_per_row):
                cols = st.columns(cols_per_row)
                for col, (item_id, item) in zip(
                    cols, filtered_items[i : i + cols_per_row]
                ):
                    with col:
                        with st.container(border=True):
                            item_img = load_product_image(
                                item["image_file"],
                                item["name"],
                                item.get("category", "General"),
                            )
                            st.image(item_img, use_container_width=True)
                            st.markdown(f"**{item['name']}**")
                            st.caption(
                                f"{item.get('category', '')} • {currency}{item['price']:,.2f}"
                            )

                            current_qty = st.session_state.cart.get(item_id, 0)
                            c_minus, c_qty, c_plus = st.columns([1, 1, 1])
                            c_minus.button(
                                "-",
                                key=f"grid_sub_{item_id}",
                                on_click=sub_qty,
                                args=(item_id,),
                                disabled=(current_qty == 0),
                                use_container_width=True,
                            )
                            c_qty.markdown(
                                f"<div style='text-align:center; padding-top:6px; font-weight:bold;'>{current_qty}</div>",
                                unsafe_allow_html=True,
                            )
                            c_plus.button(
                                "+",
                                key=f"grid_add_{item_id}",
                                on_click=add_qty,
                                args=(item_id,),
                                use_container_width=True,
                            )

    # --- Current Order & Checkout ---
    with right_col:
        st.subheader(f"Current Order ({st.session_state.order_ref})")

        if st.session_state.last_saved_msg:
            if st.session_state.last_sync_ok:
                st.success(st.session_state.last_saved_msg)
            else:
                st.warning(st.session_state.last_saved_msg)

        if not st.session_state.cart:
            st.info("Cart is empty. Click + on any item to start an order.")
        else:
            total_amount = 0.0
            for item_id, qty in list(st.session_state.cart.items()):
                if item_id not in products:
                    continue
                item = products[item_id]
                line_total = item["price"] * qty
                total_amount += line_total

                with st.container(border=True):
                    top_r1, top_r2 = st.columns([3, 1])
                    top_r1.markdown(
                        f"**{item['name']}**  \n{currency}{item['price']:,.2f} x {qty} = **{currency}{line_total:,.2f}**"
                    )
                    top_r2.button(
                        "Remove",
                        key=f"del_{item_id}",
                        on_click=remove_item,
                        args=(item_id,),
                        use_container_width=True,
                    )

                    b1, b2, _ = st.columns([1, 1, 2])
                    b1.button(
                        "-",
                        key=f"cart_sub_{item_id}",
                        on_click=sub_qty,
                        args=(item_id,),
                        use_container_width=True,
                    )
                    b2.button(
                        "+",
                        key=f"cart_add_{item_id}",
                        on_click=add_qty,
                        args=(item_id,),
                        use_container_width=True,
                    )

            st.divider()
            st.markdown(f"### Total: {currency}{total_amount:,.2f}")

            payment_method = st.radio(
                "Payment Method",
                options=["GCash", "Cash"],
                horizontal=True,
            )

            if payment_method == "GCash":
                btn_col1, btn_col2 = st.columns(2)
                if btn_col1.button(
                    "Show GCash QR",
                    type="primary",
                    use_container_width=True,
                ):
                    st.session_state.show_qr = True

                btn_col2.button(
                    "Clear Order", on_click=reset_order, use_container_width=True
                )

                if st.session_state.show_qr:
                    st.divider()
                    gcash_img = get_gcash_qr()

                    with st.container(border=True):
                        st.markdown("#### Scan with GCash App")
                        st.markdown(
                            f"**Amount to Enter:** `{currency}{total_amount:,.2f}`  \n"
                            f"**Account Name:** {merchant_name}  \n"
                            f"**GCash Number:** {account_id}  \n"
                            f"**Order Ref:** `{st.session_state.order_ref}`"
                        )

                        if gcash_img is not None:
                            st.image(gcash_img, width=250)
                        else:
                            st.warning(
                                "No GCash QR uploaded yet. Upload it in Settings at the top."
                            )

                    if st.button(
                        "Confirm GCash Payment & Sync",
                        type="primary",
                        use_container_width=True,
                    ):
                        completed_ref = st.session_state.order_ref
                        sync_ok, sync_msg = log_transaction(
                            order_ref=completed_ref,
                            payment_method="GCash",
                            cart=st.session_state.cart,
                            products_catalog=products,
                            total_amount=total_amount,
                            amount_tendered=total_amount,
                            change_given=0.0,
                            sheet_url=sheet_url,
                        )
                        st.session_state.last_sync_ok = sync_ok
                        st.session_state.last_saved_msg = (
                            f"Order {completed_ref} ({currency}{total_amount:,.2f} GCash) recorded. {sync_msg}"
                        )
                        reset_order()
                        st.rerun()

            else:
                cash_tendered = st.number_input(
                    f"Cash Received ({currency})",
                    min_value=0.0,
                    value=float(total_amount),
                    step=10.0,
                )
                change_due = max(0.0, cash_tendered - total_amount)
                if cash_tendered < total_amount:
                    st.warning(
                        f"Insufficient cash: short by {currency}{total_amount - cash_tendered:,.2f}"
                    )
                else:
                    st.markdown(f"**Change Due:** `{currency}{change_due:,.2f}`")

                c_col1, c_col2 = st.columns(2)
                if c_col1.button(
                    "Confirm Cash Payment & Sync",
                    type="primary",
                    disabled=(cash_tendered < total_amount),
                    use_container_width=True,
                ):
                    completed_ref = st.session_state.order_ref
                    sync_ok, sync_msg = log_transaction(
                        order_ref=completed_ref,
                        payment_method="Cash",
                        cart=st.session_state.cart,
                        products_catalog=products,
                        total_amount=total_amount,
                        amount_tendered=cash_tendered,
                        change_given=change_due,
                        sheet_url=sheet_url,
                    )
                    st.session_state.last_sync_ok = sync_ok
                    st.session_state.last_saved_msg = (
                        f"Order {completed_ref} ({currency}{total_amount:,.2f} Cash, Change {currency}{change_due:,.2f}) recorded. {sync_msg}"
                    )
                    reset_order()
                    st.rerun()

                c_col2.button(
                    "Clear Order", on_click=reset_order, use_container_width=True
                )

# ==========================================
# TAB 2: MANAGE ITEMS & PICTURES
# ==========================================
with tab_manage:
    col_edit, col_add = st.columns(2, gap="large")

    with col_edit:
        st.subheader("Edit Item / Change Picture")
        if not products:
            st.info("No items available to edit.")
        else:
            product_ids = list(products.keys())
            selected_id = st.selectbox(
                "Select Item to Edit",
                options=product_ids,
                format_func=lambda x: f"{products[x]['name']} ({products[x].get('category', 'General')})",
            )

            current_item = products[selected_id]
            current_img = load_product_image(
                current_item["image_file"],
                current_item["name"],
                current_item.get("category", "General"),
            )
            st.image(current_img, caption="Current Picture", width=240)

            category_options = list(CATEGORY_COLORS.keys())
            current_cat = current_item.get("category", "Coffee-Based")
            if current_cat not in category_options:
                category_options.append(current_cat)

            new_name = st.text_input("Item Name", value=current_item["name"])
            new_category = st.selectbox(
                "Category",
                options=category_options,
                index=category_options.index(current_cat),
            )
            new_price = st.number_input(
                "Price",
                min_value=0.0,
                value=float(current_item["price"]),
                step=5.0,
            )
            uploaded_pic = st.file_uploader(
                "Upload New Picture (PNG/JPG)",
                type=["png", "jpg", "jpeg"],
                key=f"uploader_{selected_id}",
            )

            act_col1, act_col2 = st.columns(2)
            if act_col1.button("Save Changes", type="primary", use_container_width=True):
                if not new_name.strip():
                    st.error("Item name cannot be empty.")
                else:
                    products[selected_id]["name"] = new_name.strip()
                    products[selected_id]["category"] = new_category
                    products[selected_id]["price"] = new_price
                    if uploaded_pic is not None:
                        formatted_img = format_product_image(uploaded_pic)
                        products[selected_id]["image_file"] = save_product_image(
                            selected_id, formatted_img
                        )
                    save_data(st.session_state.pos_data)
                    st.success(f"Saved {new_name} to mamre_pos_data.json.")
                    st.rerun()

            if act_col2.button("Delete Item", use_container_width=True):
                old_file = IMAGES_DIR / current_item["image_file"]
                if old_file.exists():
                    old_file.unlink()
                del products[selected_id]
                st.session_state.cart.pop(selected_id, None)
                save_data(st.session_state.pos_data)
                st.rerun()

    with col_add:
        st.subheader("Add New Product")
        with st.form("add_product_form", clear_on_submit=True):
            add_name = st.text_input("Product Name", placeholder="e.g., Iced Caramel Latte")
            add_category = st.selectbox(
                "Category", options=list(CATEGORY_COLORS.keys())
            )
            add_price = st.number_input(
                "Price", min_value=0.0, value=150.0, step=5.0
            )
            add_pic = st.file_uploader(
                "Product Picture (Optional)", type=["png", "jpg", "jpeg"]
            )
            submitted = st.form_submit_button("Add to Menu")

            if submitted:
                if not add_name.strip():
                    st.error("Please enter a product name.")
                else:
                    new_id = f"mamre_{int(datetime.now().timestamp())}_{random.randint(100, 999)}"
                    bg_color = CATEGORY_COLORS.get(add_category, "#6F4E37")
                    img = (
                        format_product_image(add_pic)
                        if add_pic is not None
                        else make_placeholder(add_name.strip(), bg_color)
                    )
                    filename = save_product_image(new_id, img)
                    products[new_id] = {
                        "name": add_name.strip(),
                        "price": add_price,
                        "category": add_category,
                        "image_file": filename,
                    }
                    save_data(st.session_state.pos_data)
                    st.success(f"Added {add_name} and saved permanently.")
                    st.rerun()