"""Load the full Coffee Club menu into the database (safe to re-run).

Usage:
  python manage.py seed_menu                    add/rename items, create pictures for items without one
  python manage.py seed_menu --refresh-images   re-create ALL pictures (real photos in menu_photos/ win)

Real photos: put files named <product-slug>.jpg|png|webp in the menu_photos/ folder
(see menu_photos/FILENAMES.txt) and run seed_menu --refresh-images.
"""
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from cafe.imagegen import product_image_bytes
from cafe.models import Category, Product

# flags: b = bestseller, c = chef's pick
MENU = [('Artisan Hot Coffee',
  'hot-coffee',
  'Freshly pulled and served piping hot.',
  [('Classic Espresso', 79, 'A bold, concentrated shot with a rich golden crema.', ''),
   ('Café Americano', 99, 'Smooth espresso lengthened with hot water.', ''),
   ('Classic Cappuccino', 119, 'Equal parts espresso, steamed milk and velvety foam.', 'b'),
   ('Café Latte', 129, 'Silky steamed milk poured over a double espresso.', ''),
   ('Café Mocha', 149, 'Espresso, chocolate and steamed milk in perfect balance.', 'b'),
   ('Roasted Hazelnut Latte', 159, 'A creamy latte lifted with roasted hazelnut syrup.', 'c'),
   ('Caramel Macchiato', 159, 'Vanilla milk, espresso and a buttery caramel drizzle.', ''),
   ('Signature Hot Chocolate', 139, 'Thick, comforting cocoa topped with whipped cream.', '')]),
 ('Chilled Coffee',
  'cold-coffee',
  'Chilled, creamy and made to refresh.',
  [('Classic Iced Coffee', 119, 'Our everyday blended cold coffee, smooth and creamy.', 'b'),
   ('Iced Americano', 109, 'Espresso over ice for a crisp, clean sip.', ''),
   ('Vanilla Bean Iced Latte', 139, 'Cold milk, espresso and a hint of vanilla.', ''),
   ('Caramel Coffee Frappé', 159, 'Blended coffee with caramel and a whipped finish.', ''),
   ('Mocha Coffee Frappé', 159, 'Coffee and chocolate blended into a frosty treat.', ''),
   ('Oreo Cookie Cold Coffee', 169, 'Cold coffee blended with crushed Oreo cookies.', 'c'),
   ('Fudge Brownie Cold Coffee', 189, 'Cold coffee with fudgy brownie pieces and chocolate sauce.', ''),
   ('Spanish Iced Latte', 179, 'Sweetened condensed milk meets espresso over ice.', 'c')]),
 ('Handcrafted Milkshakes',
  'milkshakes',
  'Thick, indulgent and perfect for sharing.',
  [('Classic Chocolate Milkshake', 139, 'Classic chocolate ice cream shake, thick and cold.', ''),
   ('Strawberry Cream Milkshake', 139, 'Fresh strawberry flavour blended with creamy ice cream.', ''),
   ('Vanilla Bean Milkshake', 129, 'A smooth, timeless vanilla milkshake.', ''),
   ('Oreo Overload Milkshake', 169, 'Packed with Oreo crumbs and topped with cream.', 'b'),
   ('KitKat Crunch Milkshake', 169, 'Chocolate shake loaded with crunchy KitKat pieces.', ''),
   ('Fudge Brownie Blast Milkshake', 189, 'Brownie chunks blended into rich chocolate ice cream.', ''),
   ('Nutella Hazelnut Milkshake', 199, 'Creamy hazelnut-chocolate spread in a thick shake.', 'c'),
   ('Biscoff Caramel Milkshake', 199, 'Caramelised Biscoff cookie flavour with a crumble top.', 'c')]),
 ('Sparkling Mocktails & Sodas',
  'mocktails',
  'Bright, bubbly and refreshing.',
  [('Fresh Lime Soda', 89, 'Fresh lime and sparkling soda, sweet or salted.', ''),
   ('Blue Lagoon Mocktail', 119, 'Blue curaçao-style syrup, lemon and soda over ice.', 'b'),
   ('Green Apple Sparkler', 119, 'Tart green apple with a sparkling finish.', ''),
   ('Strawberry Fizz Soda', 129, 'Sweet strawberry bubbles over crushed ice.', ''),
   ('Watermelon Mint Cooler', 119, 'Juicy watermelon and cool mint with soda.', ''),
   ('Peach Sparkler', 129, 'Soft peach flavour with a sparkling lift.', ''),
   ('Passion Fruit Cooler', 139, 'Tropical passion fruit, tangy and refreshing.', ''),
   ('Rainbow Fruit Sparkler', 149, 'A colourful layered mix of fruity flavours and soda.', '')]),
 ('Desi Coolers & Masala Sodas',
  'khatta-meetha',
  'Desi flavours with a fizzy twist.',
  [('Kala Khatta Soda', 99, 'Tangy-sweet jamun-style kala khatta with soda.', 'c'),
   ('Tamarind Masala Cooler', 109, 'Tamarind, chaat masala and ice for a zingy cooler.', ''),
   ('Raw Mango Aam Panna', 99, 'Raw mango cooler with roasted cumin and mint.', ''),
   ('Jaljeera Sparkling Soda', 99, 'Classic jaljeera spices with a sparkling kick.', ''),
   ('Nimbu Pudina Shikanji', 99, 'Lemon, mint and masala, the Indian summer favourite.', ''),
   ('Guava Chilli Cooler', 129, 'Sweet guava with a gentle chilli-masala heat.', ''),
   ('Masala Orange Soda', 119, 'Orange soda with a pinch of spicy masala.', ''),
   ('Kokum Sweet & Sour Cooler', 119, 'Cooling kokum with a balanced sweet-sour taste.', '')]),
 ('Fries & Small Plates',
  'fries-snacks',
  'Crispy, shareable bites.',
  [('Classic Sea Salt Fries', 99, 'Golden, crisp and lightly salted.', ''),
   ('Peri Peri Fries', 119, 'Tossed in fiery peri peri seasoning.', 'b'),
   ('Loaded Cheese Fries', 159, 'Fries smothered in melted cheese sauce and toppings.', 'b'),
   ('Loaded Mexican Nachos', 149, 'Crunchy nachos with salsa, cheese and jalapeños.', ''),
   ('Jalapeño Cheese Poppers', 159, 'Crispy bites with a molten cheese and jalapeño centre.', ''),
   ('Crispy Onion Rings', 129, 'Crunchy battered onion rings with dip.', ''),
   ('Chilli Garlic Potato Bites', 139, 'Crisp potato bites tossed in chilli garlic seasoning.', ''),
   ('Tandoori Paneer Nuggets', 169, 'Paneer nuggets with a smoky tandoori coating.', '')]),
 ('Grilled Sandwiches & Wraps',
  'sandwiches-wraps',
  'Freshly grilled and generously filled.',
  [('Garden Veg Grilled Sandwich', 119, 'Fresh vegetables and cheese, grilled until golden.', ''),
   ('Bombay Masala Sandwich', 129, 'Street-style sandwich with spicy chutney and veggies.', ''),
   ('Cheese & Corn Sandwich', 149, 'Sweet corn and melted cheese between toasted bread.', ''),
   ('Paneer Tikka Sandwich', 169, 'Marinated paneer tikka with onions and mint chutney.', 'c'),
   ('Classic Veg Club Sandwich', 179, 'Triple-layered sandwich with veggies, cheese and sauce.', ''),
   ('Spicy Paneer Wrap', 169, 'Spiced paneer, crunchy veg and sauce in a soft wrap.', ''),
   ('Mexican Veg Wrap', 159, 'Beans, veggies and salsa wrapped with cheese.', ''),
   ('Cheese Chilli Toast', 129, 'Crisp toast topped with cheese and green chilli.', '')]),
 ('Pizzas & Garlic Breads',
  'pizza-garlic-bread',
  'Hot from the oven.',
  [('Classic Margherita Pizza', 159, 'Tomato sauce, mozzarella and basil on a thin base.', 'b'),
   ('Farmhouse Pizza', 189, 'Loaded with capsicum, onion, mushroom and corn.', ''),
   ('Peri Peri Veg Pizza', 189, 'Veggies and mozzarella with a peri peri kick.', ''),
   ('Paneer Tikka Pizza', 219, 'Tandoori paneer, onions and capsicum with cheese.', 'b'),
   ('Mexican Fiesta Pizza', 199, 'Jalapeños, beans, corn and spicy Mexican seasoning.', ''),
   ('Classic Garlic Bread', 109, 'Buttery garlic bread, toasted until crisp.', ''),
   ('Cheese Garlic Bread', 129, 'Garlic bread topped with bubbling mozzarella.', ''),
   ('Chilli Cheese Garlic Bread', 149, 'Cheesy garlic bread with green chilli and herbs.', '')]),
 ('Gourmet Burgers',
  'burgers',
  'Stacked high, served fresh.',
  [('Classic Veg Burger', 129, 'Crisp veg patty, lettuce, tomato and house sauce.', ''),
   ('Crispy Aloo Tikki Burger', 139, 'Spiced potato tikki with chutney and onions.', 'b'),
   ('Cheese Burst Burger', 159, 'Crunchy patty with a molten cheese centre.', ''),
   ('Peri Peri Crunch Burger', 169, 'Crispy patty tossed in peri peri sauce.', ''),
   ('Mexican Salsa Burger', 169, 'Bean patty with fresh salsa and jalapeños.', ''),
   ('Tandoori Paneer Burger', 189, 'Smoky tandoori paneer with mint mayo.', ''),
   ('Double Cheese Burger', 199, 'Two cheese slices over a crisp veg patty.', ''),
   ('Loaded Club Burger', 219, 'Our biggest burger with double patty, cheese and sauces.', 'c')]),
 ('Desserts & Waffles',
  'desserts',
  "Because there's always room for dessert.",
  [('Fudge Chocolate Brownie', 99, 'Rich, fudgy chocolate brownie.', ''),
   ('Brownie à la Mode', 149, 'Warm brownie topped with a scoop of vanilla ice cream.', ''),
   ('Chocolate Drizzle Waffle', 139, 'Crisp waffle drizzled with chocolate sauce.', ''),
   ('Nutella Hazelnut Waffle', 179, 'Warm waffle generously spread with Nutella.', 'c'),
   ('Oreo Crumble Waffle', 169, 'Waffle topped with Oreo crumble and chocolate sauce.', ''),
   ('Mini Pancake Bites', 149, 'Fluffy mini pancakes with maple syrup and chocolate.', ''),
   ('Molten Chocolate Lava Cake', 129, 'A warm cake with a gooey molten chocolate centre.', ''),
   ('Sizzling Brownie', 189, 'Brownie and ice cream served sizzling with hot chocolate sauce.', 'b')]),
 ('Teas & Iced Teas',
  'tea-refreshments',
  'Comforting cups and cool iced teas.',
  [('Masala Chai', 49, 'Strong Indian tea simmered with warming spices.', 'b'),
   ('Fresh Ginger Tea', 49, 'Fresh ginger tea, soothing and aromatic.', ''),
   ('Green Tea', 69, 'Light, clean and antioxidant-rich.', ''),
   ('Lemon Iced Tea', 99, 'Classic iced tea with a fresh lemon twist.', ''),
   ('Peach Iced Tea', 119, 'Chilled tea with sweet peach flavour.', ''),
   ('Strawberry Iced Tea', 119, 'Fruity strawberry iced tea over ice.', ''),
   ('Mint Iced Tea', 109, 'Cooling mint infused in chilled tea.', ''),
   ('Honey Lemon Tea', 79, 'Warm tea with honey and a squeeze of lemon.', '')]),
 ('Coffee Club Signatures',
  'signature-specials',
  'Created by us. Loved by you.',
  [('Club Signature Cold Coffee', 179, 'Our house blend cold coffee with cream and a chocolate finish.', 'bc'),
   ('Midnight Chocolate Milkshake', 199, 'Dark chocolate shake, deep and decadent.', 'c'),
   ('Spicy Guava Explosion', 149, 'Guava, chilli and masala in a bold, fizzy cooler.', 'c'),
   ('Chatpata Imli Fizz', 129, 'Tangy tamarind and spice with a fizzy lift.', 'c'),
   ('Biscoff Dream Frappe', 199, 'Biscoff cookie frappe with caramel and crumble.', 'c'),
   ('Firecracker Peri Peri Fries', 169, 'Extra-spicy fries with our signature firecracker seasoning.', ''),
   ('Brownie Sundae Bowl', 179, 'Brownie, ice cream, nuts and sauces in one bowl.', ''),
   ('Rainbow Layered Sparkler', 149, 'A colourful layered mix of fruity flavours and soda.', '')]),
 ('Hangout Combos',
  'hangout-combos',
  'Made for sharing. Priced for hanging out.',
  [('Study Break', 189, 'Cold Coffee + Fries', 'b'),
   ('Sweet Tooth', 259, 'Brownie + Chocolate Shake', ''),
   ('Bestie Combo', 399, '2 Cold Coffees + Loaded Fries', 'b'),
   ('Chilling Duo', 399, '2 Burgers + 2 Lime Sodas', ''),
   ('Movie Mood', 299, 'Nachos + 2 Fizzy Drinks', ''),
   ('Coffee Date', 399, '2 Signature Coffees + Waffle', ''),
   ('Club Party Box', 599, '2 Burgers + Fries + 2 Drinks + Nachos', 'c')])]

# (category slug, new name) -> previous name, so renames update existing rows instead of duplicating them.
LEGACY = {('burgers', 'Crispy Aloo Tikki Burger'): 'Aloo Tikki Burger',
 ('cold-coffee', 'Caramel Coffee Frappé'): 'Caramel Frappe',
 ('cold-coffee', 'Classic Iced Coffee'): 'Classic Cold Coffee',
 ('cold-coffee', 'Fudge Brownie Cold Coffee'): 'Brownie Cold Coffee',
 ('cold-coffee', 'Mocha Coffee Frappé'): 'Mocha Frappe',
 ('cold-coffee', 'Oreo Cookie Cold Coffee'): 'Oreo Cold Coffee',
 ('cold-coffee', 'Vanilla Bean Iced Latte'): 'Vanilla Iced Latte',
 ('desserts', 'Brownie à la Mode'): 'Brownie with Ice Cream',
 ('desserts', 'Chocolate Drizzle Waffle'): 'Chocolate Waffle',
 ('desserts', 'Fudge Chocolate Brownie'): 'Chocolate Brownie',
 ('desserts', 'Molten Chocolate Lava Cake'): 'Choco Lava Cake',
 ('desserts', 'Nutella Hazelnut Waffle'): 'Nutella Waffle',
 ('desserts', 'Oreo Crumble Waffle'): 'Oreo Waffle',
 ('fries-snacks', 'Classic Sea Salt Fries'): 'Classic Salted Fries',
 ('fries-snacks', 'Crispy Onion Rings'): 'Onion Rings',
 ('fries-snacks', 'Jalapeño Cheese Poppers'): 'Cheese Jalapeño Poppers',
 ('fries-snacks', 'Loaded Cheese Fries'): 'Cheesy Loaded Fries',
 ('fries-snacks', 'Loaded Mexican Nachos'): 'Mexican Nachos',
 ('hot-coffee', 'Café Americano'): 'Americano',
 ('hot-coffee', 'Classic Cappuccino'): 'Cappuccino',
 ('hot-coffee', 'Classic Espresso'): 'Espresso',
 ('hot-coffee', 'Roasted Hazelnut Latte'): 'Hazelnut Latte',
 ('hot-coffee', 'Signature Hot Chocolate'): 'Hot Chocolate',
 ('khatta-meetha', 'Jaljeera Sparkling Soda'): 'Jaljeera Sparkler',
 ('khatta-meetha', 'Kokum Sweet & Sour Cooler'): 'Sweet & Sour Kokum Cooler',
 ('khatta-meetha', 'Masala Orange Soda'): 'Masala Orange Fizz',
 ('khatta-meetha', 'Raw Mango Aam Panna'): 'Kaccha Aam Panna',
 ('khatta-meetha', 'Tamarind Masala Cooler'): 'Imli Masala Cooler',
 ('milkshakes', 'Biscoff Caramel Milkshake'): 'Biscoff Shake',
 ('milkshakes', 'Classic Chocolate Milkshake'): 'Chocolate Shake',
 ('milkshakes', 'Fudge Brownie Blast Milkshake'): 'Brownie Blast',
 ('milkshakes', 'KitKat Crunch Milkshake'): 'KitKat Crunch',
 ('milkshakes', 'Nutella Hazelnut Milkshake'): 'Nutella Shake',
 ('milkshakes', 'Oreo Overload Milkshake'): 'Oreo Overload',
 ('milkshakes', 'Strawberry Cream Milkshake'): 'Strawberry Shake',
 ('milkshakes', 'Vanilla Bean Milkshake'): 'Vanilla Shake',
 ('mocktails', 'Blue Lagoon Mocktail'): 'Blue Lagoon',
 ('mocktails', 'Fresh Lime Soda'): 'Classic Lime Soda',
 ('mocktails', 'Green Apple Sparkler'): 'Green Apple Fizz',
 ('mocktails', 'Peach Sparkler'): 'Peach Fizz',
 ('mocktails', 'Strawberry Fizz Soda'): 'Strawberry Soda Pop',
 ('mocktails', 'Watermelon Mint Cooler'): 'Watermelon Mint Fizz',
 ('pizza-garlic-bread', 'Cheese Garlic Bread'): 'Cheesy Garlic Bread',
 ('pizza-garlic-bread', 'Classic Margherita Pizza'): 'Margherita Pizza',
 ('pizza-garlic-bread', 'Mexican Fiesta Pizza'): 'Mexican Pizza',
 ('sandwiches-wraps', 'Cheese & Corn Sandwich'): 'Cheese Corn Sandwich',
 ('sandwiches-wraps', 'Classic Veg Club Sandwich'): 'Club Sandwich',
 ('sandwiches-wraps', 'Garden Veg Grilled Sandwich'): 'Veg Grilled Sandwich',
 ('signature-specials', 'Club Signature Cold Coffee'): 'Club Special Cold Coffee',
 ('signature-specials', 'Midnight Chocolate Milkshake'): 'Midnight Chocolate Shake',
 ('signature-specials', 'Rainbow Layered Sparkler'): 'Rainbow Fruit Sparkler',
 ('tea-refreshments', 'Fresh Ginger Tea'): 'Ginger Tea'}


PHOTO_EXTS = (".jpg", ".jpeg", ".png", ".webp")


def find_photo(slug):
    folder = Path(settings.BASE_DIR) / "menu_photos"
    for ext in PHOTO_EXTS:
        f = folder / f"{slug}{ext}"
        if f.exists():
            return f
    return None


class Command(BaseCommand):
    help = "Load the Coffee Club menu (categories and products) and their pictures."

    def add_arguments(self, parser):
        parser.add_argument("--no-images", action="store_true", help="Do not create pictures.")
        parser.add_argument("--refresh-images", action="store_true", help="Replace every picture (real photos in menu_photos/ are used first).")

    def handle(self, *args, **opts):
        created = 0
        for order, (cat_name, slug, desc, items) in enumerate(MENU, start=1):
            cat, _ = Category.objects.update_or_create(slug=slug, defaults={"name": cat_name, "description": desc, "order": order})
            for name, price, description, flags in items:
                product = Product.objects.filter(category=cat, name=name).first()
                if not product:
                    old = LEGACY.get((slug, name))
                    product = Product.objects.filter(category=cat, name=old).first() if old else None
                    if product:  # rename in place; keep price/flags/image chosen by staff
                        product.name, product.slug = name, ""
                        product.save()
                if not product:
                    product = Product.objects.create(
                        category=cat, name=name, price=price, description=description,
                        is_bestseller="b" in flags, is_chefs_pick="c" in flags)
                    created += 1
                if opts["no_images"]:
                    continue
                photo = find_photo(product.slug)
                if photo and (opts["refresh_images"] or not product.image):
                    product.image.save(f"{product.slug}{photo.suffix.lower()}", ContentFile(photo.read_bytes()), save=True)
                elif opts["refresh_images"] or not product.image:
                    product.image.save(f"{product.slug}.jpg", ContentFile(product_image_bytes(name, slug)), save=True)
        if not Product.objects.filter(is_todays_special=True).exists():
            p = Product.objects.filter(name="Club Signature Cold Coffee").first()
            if p:
                p.is_todays_special = True
                p.save()
        self.stdout.write(self.style.SUCCESS(
            f"Menu ready: {Category.objects.count()} categories, {Product.objects.count()} products ({created} new)."))
