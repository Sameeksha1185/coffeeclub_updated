# Coffee Club - Django café ordering website

Premium "Espresso Luxury" café site: menu (103 items, 13 categories incl. combos), search / filter / sort / pagination,
session cart (AJAX), checkout that saves real orders, separate Customer and Worker logins, staff dashboard, Django admin.

## Run it

```bash
python -m venv venv
venv\Scripts\activate          # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python manage.py makemigrations cafe
python manage.py migrate
python manage.py seed_menu              # loads menu + generates product images
python manage.py createsuperuser        # this account is staff: use it for /staff/ and /admin/
python manage.py runserver
```
Open http://127.0.0.1:8000/  -  Staff dashboard: /staff/  -  Django admin: /admin/

Run the automated tests: `python manage.py test`

Optional café details (phone, address, hours, social links) come from environment variables: see `.env.example`.
Anything left blank is hidden on the site.

## Lab requirement -> where it lives
| Requirement | Location |
|---|---|
| Basic webpage with HTML & CSS | `lab_experiments/experiment1_basic_page/` and the whole `templates/` + `static/css/style.css` |
| Form validation with JavaScript | `lab_experiments/experiment1_basic_page/validate.js`, `static/js/validate.js` (register, login, checkout, contact, profile) |
| Django project, templates, dynamic content | `templates/`, `cafe/views.py` |
| Django administration & login | `/admin/`, `cafe/admin.py`, `/accounts/login/` |
| CRUD with Django ORM | Staff dashboard: `product_create / product_edit / product_delete / dashboard_products` in `cafe/views.py` |
| Signup, Login, Logout | `register`, `LoginView`, `LogoutView` (`cafe/urls.py`, `cafe/forms.py`) |
| Profile image upload + validation | `Profile.image`, `ProfileUpdateForm.clean_image` (2 MB limit, Pillow checks it is a real image) |
| Pagination | `menu`, `orders`, `dashboard_products`, `dashboard_orders` using `Paginator`; `templates/partials/_pagination.html` |

## Notes
* Product pictures are generated illustrations so every item has a distinct image. Replace any of them with real photos via
  Staff Dashboard > Menu items > Edit. Replace `static/img/hero.jpg` with a real café photo for the hero banner.
* Payment is not integrated: checkout saves the order and payment is taken at the café.
* Reward points = 1 per Rs.10 on completed orders, computed from real orders. Redeeming points is not implemented.
* Cafe contact details are intentionally not invented; set them via environment variables.

## Pictures and names
* `python manage.py seed_menu --refresh-images` rebuilds every picture (generated per item, coloured by flavour).
* To use REAL photos: copy your photos into `menu_photos/` using the file names listed in `menu_photos/FILENAMES.txt`,
  then run `python manage.py seed_menu --refresh-images`. Photos always take priority over generated pictures.
* Already have a database? Just run `python manage.py seed_menu --refresh-images`: items are renamed in place (no duplicates).

## Customer login vs Worker login
| | Customer | Worker (employee) |
|---|---|---|
| Sign in page | `/accounts/login/` | `/staff/login/` |
| Sign up page | `/accounts/register/` (name, email, phone, username) | `/staff/register/` (Employee ID, work email, **worker access code**) |
| Can do | browse, add to cart, **place orders**, profile, order history | **edit menu**, upload photos, change prices/availability, manage order status |
| Cannot do | open the staff dashboard | place orders |

* A worker account is refused on the customer login page and a customer account is refused on the worker login page.
* Worker sign-up needs the access code in the `STAFF_SIGNUP_CODE` environment variable. While `DJANGO_DEBUG=1` the demo
  code is `CLUB-STAFF-2026`. In production it is blank (worker sign-up off) until you set your own code; you can also
  create workers in `/admin/` by ticking "Staff status".
* Checkout now requires a customer login.

## Real menu photos (fast way)
Staff Dashboard > **Menu photos**: select many photos at once. Each file is matched to a menu item by its name
(`cafe-latte.jpg` -> Cafe Latte); the page lists the exact name for every item.
