# Field Options Reference

---

## Package Size (Shipping)

| Display Label     | Weight limit | Selector ID              | Recommended for        |
|-------------------|--------------|--------------------------|------------------------|
| Extra extra small | Under 4oz    | shippingMethods-item-0   | Accessories, jewelry   |
| Extra small       | Under 8oz    | shippingMethods-item-1   | Light tops, accessories|
| Small             | Under 12oz   | shippingMethods-item-2   | Most clothing (default)|
| Medium            | Under 1lb    | shippingMethods-item-3   | Jeans, heavier items   |
| Large             | Under 2lb    | shippingMethods-item-4   | Coats, boots           |
| Extra large       | Under 10lb   | shippingMethods-item-5   | Bulky outerwear        |

**Default for clothing:** Small (under 12oz)

---

## Color (British spelling: `colour` in DOM)

Up to 2 selections. Options with their item IDs:

| colour-item-0  | Black   | colour-item-7  | Red     | colour-item-14 | Green  |
| colour-item-1  | Grey    | colour-item-8  | Burgundy| colour-item-15 | Khaki  |
| colour-item-2  | White   | colour-item-9  | Orange  | colour-item-16 | Multi  |
| colour-item-3  | Brown   | colour-item-10 | Pink    | colour-item-17 | Silver |
| colour-item-4  | Tan     | colour-item-11 | Purple  | colour-item-18 | Gold   |
| colour-item-5  | Cream   | colour-item-12 | Blue    |                |        |
| colour-item-6  | Yellow  | colour-item-13 | Navy    |                |        |

**Mapping from Claude analysis colors:**
- "forest green", "olive", "sage" → Green
- "hot pink", "rose", "blush" → Pink
- "cream", "ivory", "off-white" → Cream
- "floral" (multicolor) → Multi
- "black floral", etc. → pick dominant color

---

## Source

Up to 2 selections.
- Vintage, Preloved, Reworked / Upcycled, Custom, Handmade, Deadstock, Designer, Repaired

**Default for used clothing:** Preloved

---

## Age

Up to 1 selection.
- Modern, 00s, 90s, 80s, 70s, 60s, 50s, Antique

**Default:** Modern (unless item is clearly vintage)

---

## Style

Up to 3 selections.
- Streetwear, Sportswear, Loungewear, Goth, Retro, Boho, Western, Indie, Skater, Rave, Costume, Cosplay, Grunge, Emo, Minimalist, Preppy, Avant Garde, Punk, Glam, Regency, Casual, Utility, Futuristic, Cottage, Fairy, Kidcore, Y2K, Biker, Gorpcore, Twee, Coquette, Whimsygoth

---

## Category

Input: `input#group-input`, options in `ul#group-menu` (virtual list — type to search).

The list is flat search — type the subcategory name (e.g. "Women's dresses") and click the match. The virtual list only renders one `li` at a time as you scroll, so always use typed search rather than trying to click by index.

**Interaction:** Type enough of the label to narrow to one result, then click `li#group-item-0` (the first/only visible result).

### Full category hierarchy

**Menswear**
- Men's tops: Men's t-shirts, Men's hoodies, Men's sweatshirts, Men's sweaters, Men's cardigans, Men's shirts, Men's polo shirts, Men's blouses, Men's crop tops, Men's tank tops and camis, Men's corsets, Men's bodysuits
- Men's bottoms: Men's jeans, Men's sweatpants, Men's pants, Men's shorts, Men's leggings, Men's skirts
- Men's coats and jackets: Men's coats, Men's jackets, Men's vests
- Men's jumpsuits and rompers: Men's jumpsuits, Men's rompers, Men's overalls
- Men's suits: Men's suits, Men's tailored jackets, Men's tailored trousers, Men's vests, Men's tuxedos
- Men's footwear: Men's oxfords / brogues, Men's sneakers, Men's slides, Men's sandals, Men's flip flops, Men's slippers, Men's brogues, Men's oxfords, Men's loafers, Men's boots, Men's boat shoes, Men's espadrilles, Men's ballet shoes, Men's clogs, Men's pumps, Men's mules, Men's baby shoes
- Men's accessories: Men's caps snapbacks, Men's brooches pins, Men's body jewellery, Men's necklace, Men's bracelet anklets, Men's earrings and ear cuffs, Men's rings, Men's bags, Men's belts, Men's hats and caps, Men's gloves, Men's scarves and wraps, Men's sunglasses, Men's wallets and cardholders, Men's jewelry, Men's watches, Men's hair accessories
- Men's sleepwear: Men's pajamas, Men's robes
- Men's underwear: Men's bandeaus, Men's bras, Men's panties, Men's shapewear, Men's boxers and briefs, Men's undershirts, Men's socks, Men's tights
- Men's swimwear: Men's bikini and tankini sets, Men's bikini and tankini tops, Men's bikini and tankini bottoms, Men's swimsuits, Men's swim briefs and shorts, Men's cover ups
- Men's costume

**Womenswear**
- Women's tops: Women's t-shirts, Women's hoodies, Women's sweatshirts, Women's sweaters, Women's cardigans, Women's shirts, Women's polo shirts, Women's blouses, Women's crop tops, Women's tank tops and camis, Women's corsets, Women's bodysuits
- Women's bottoms: Women's jeans, Women's sweatpants, Women's pants, Women's shorts, Women's leggings, Women's skirts
- Women's dresses: Women's casual dresses, Women's formal dresses, Women's going out dresses, Women's prom dresses, Women's summer dresses, Women's shift dresses, Women's shirt dresses, Women's wrap dresses, Women's babydoll dresses, Women's bodycon dresses, Women's work dresses, Women's wedding dresses, Women's dresses
- Women's coats and jackets: Women's coats, Women's jackets, Women's vests
- Women's jumpsuits and rompers: Women's jumpsuits, Women's rompers, Women's overalls
- Women's suits: Women's suits, Women's tailored jackets, Women's tailored trousers, Women's vests, Women's tuxedos
- Women's footwear: Women's oxfords / brogues, Women's sneakers, Women's slides, Women's sandals, Women's flip flops, Women's slippers, Women's brogues, Women's oxfords, Women's loafers, Women's boots, Women's boat shoes, Women's espadrilles, Women's ballet shoes, Women's clogs, Women's pumps, Women's mules, Women's baby shoes
- Women's accessories: Women's caps snapbacks, Women's brooches pins, Women's body jewellery, Women's necklace, Women's bracelet anklets, Women's earrings and ear cuffs, Women's rings, Women's bags, Women's belts, Women's hats and caps, Women's gloves, Women's scarves and wraps, Women's sunglasses, Women's wallets and cardholders, Women's jewelry, Women's watches, Women's hair accessories
- Women's sleepwear: Women's pajamas, Women's robes
- Women's underwear: Women's bandeaus, Women's bras, Women's panties, Women's shapewear, Women's boxers and briefs, Women's undershirts, Women's socks, Women's tights
- Women's swimwear: Women's bikini and tankini sets, Women's bikini and tankini tops, Women's bikini and tankini bottoms, Women's swimsuits, Women's swim briefs and shorts, Women's cover ups
- Women's costume

**Kidswear**
- Kids' tops, Kids' bottoms, Kids' dresses, Kids' coats and jackets, Kids' jumpsuits and rompers, Kids' suits, Kids' footwear, Kids' accessories, Kids' sleepwear, Kids' swimwear, Kids' costume, Kids' onesies and sleepers, Kids' clothing bundles

**Everything else**
- Beauty: Bath and body, Fragrance, Haircare, Makeup, Nails, Grooming, Skincare, Tools and brushes, Face masks and coverings
- Home: Dinnerware, Furniture, Home accessories, Home appliances, Soft furnishings and textiles, Storage and organisation
- Tech accessories: Laptop bags and cases, Phone cases, Cameras and film
- Art: Collectibles, Drawings and illustrations, Mixed media, Paintings, Photography, Prints, Sculptures, Stickers
- Books and magazines: Books, Magazines
- Music: CDs and vinyl, Musical instruments
- Party supplies, Sports equipment, Toys, Umbrellas

### Mapping from Claude's `category` output
| Claude output | Type in category field |
|---------------|----------------------|
| `dresses`     | `Women's dresses`    |
| `tops`        | `Women's tops`       |
| `bottoms`     | `Women's bottoms`    |
| `jeans`       | `Women's jeans`      |
| `coats`       | `Women's coats and jackets` |
| `jackets`     | `Women's jackets`    |
| `shoes`       | `Women's footwear`   |
| `bags`        | `Women's bags`       |

---

## Condition

Input: `input#condition-input`, toggle: `button#condition-toggle-button`, options in `ul#condition-menu`.

Click the toggle button to open — all options appear without typing.

| Display label    | State DB value  |
|------------------|-----------------|
| Brand new        | `new`           |
| Like new         | `like_new`      |
| Used - Excellent | `excellent`     |
| Used - Good      | `good`          |
| Used - Fair      | `fair`          |

### Mapping from Claude's `condition` output
| Claude output | Type in condition field |
|---------------|------------------------|
| `new`         | `Brand new`            |
| `like_new`    | `Like new`             |
| `excellent`   | `Used - Excellent`     |
| `good`        | `Used - Good`          |
| `fair`        | `Used - Fair`          |
