
# DAYORA - Global Food Intelligence
# Free local food database

import difflib


FOODS = [
    {
        "name": "Biryani",
        "country": "India",
        "cuisine": "Indian",
        "meal": "Lunch / Dinner",
        "ingredients": "Rice, spices, vegetables or meat, onions, herbs and yogurt",
        "description": "A fragrant rice dish cooked with aromatic spices and vegetables or meat.",
        "preparation": "Rice and the prepared masala are layered or cooked together with spices.",
        "similar": "Pulao, Kabsa"
    },
    {
        "name": "Poha",
        "country": "India",
        "cuisine": "Indian",
        "meal": "Breakfast",
        "ingredients": "Flattened rice, onion, mustard seeds, turmeric, peanuts and lemon",
        "description": "A popular Indian breakfast made with flattened rice.",
        "preparation": "Flattened rice is softened and cooked with seasoned onions and spices.",
        "similar": "Upma, Sabudana Khichdi"
    },
    {
        "name": "Dosa",
        "country": "India",
        "cuisine": "South Indian",
        "meal": "Breakfast",
        "ingredients": "Rice, urad dal, salt and oil",
        "description": "A thin, crispy South Indian pancake.",
        "preparation": "A fermented rice and lentil batter is spread thinly on a hot pan.",
        "similar": "Uttapam, Pesarattu"
    },
    {
        "name": "Ramen",
        "country": "Japan",
        "cuisine": "Japanese",
        "meal": "Lunch / Dinner",
        "ingredients": "Noodles, broth, soy sauce or miso, vegetables and toppings",
        "description": "A Japanese noodle soup served in a flavourful broth.",
        "preparation": "Noodles are served in hot broth with vegetables and selected toppings.",
        "similar": "Udon, Soba"
    },
    {
        "name": "Sushi",
        "country": "Japan",
        "cuisine": "Japanese",
        "meal": "Lunch / Dinner",
        "ingredients": "Seasoned rice, seaweed, vegetables and sometimes seafood",
        "description": "A Japanese dish made with specially seasoned rice and different fillings.",
        "preparation": "Seasoned rice is shaped or rolled with selected fillings.",
        "similar": "Onigiri, Kimbap"
    },
    {
        "name": "Tteokbokki",
        "country": "South Korea",
        "cuisine": "Korean",
        "meal": "Snack",
        "ingredients": "Rice cakes, gochujang, soy sauce, sugar and sometimes fish cakes",
        "description": "A popular Korean street food featuring chewy rice cakes in a spicy sauce.",
        "preparation": "Rice cakes are simmered in a spicy, savoury sauce.",
        "similar": "Rabokki, Jjajang Tteokbokki"
    },
    {
        "name": "Bibimbap",
        "country": "South Korea",
        "cuisine": "Korean",
        "meal": "Lunch / Dinner",
        "ingredients": "Rice, vegetables, gochujang, sesame oil and optional egg or meat",
        "description": "A Korean mixed rice bowl with colourful toppings.",
        "preparation": "Rice is topped with prepared vegetables and other ingredients, then mixed.",
        "similar": "Bulgogi Rice Bowl, Kimbap"
    },
    {
        "name": "Pasta",
        "country": "Italy",
        "cuisine": "Italian",
        "meal": "Lunch / Dinner",
        "ingredients": "Pasta, tomatoes or cream, herbs, cheese and vegetables",
        "description": "A popular Italian food with many shapes, sauces and recipes.",
        "preparation": "Pasta is boiled and combined with a prepared sauce.",
        "similar": "Lasagna, Macaroni"
    },
    {
        "name": "Lasagna",
        "country": "Italy",
        "cuisine": "Italian",
        "meal": "Lunch / Dinner",
        "ingredients": "Pasta sheets, tomato sauce, cheese and vegetables or meat",
        "description": "An Italian baked dish made with layers of pasta and filling.",
        "preparation": "Pasta sheets and sauce are layered and baked.",
        "similar": "Baked Ziti, Cannelloni"
    },
    {
        "name": "Pizza",
        "country": "Italy",
        "cuisine": "Italian",
        "meal": "Lunch / Dinner",
        "ingredients": "Dough, tomato sauce, cheese and toppings",
        "description": "A baked flatbread topped with sauce, cheese and other ingredients.",
        "preparation": "Dough is shaped, topped and baked in an oven.",
        "similar": "Focaccia, Calzone"
    },
    {
        "name": "Tacos",
        "country": "Mexico",
        "cuisine": "Mexican",
        "meal": "Lunch / Dinner",
        "ingredients": "Tortillas, beans or meat, vegetables, salsa and herbs",
        "description": "A Mexican dish served in a folded or rolled tortilla.",
        "preparation": "A tortilla is filled with prepared ingredients and toppings.",
        "similar": "Quesadilla, Burrito"
    },
    {
        "name": "Burrito",
        "country": "Mexico",
        "cuisine": "Mexican",
        "meal": "Lunch / Dinner",
        "ingredients": "Flour tortilla, rice, beans, vegetables and optional meat",
        "description": "A filled and wrapped Mexican-style tortilla.",
        "preparation": "Fillings are placed inside a tortilla and wrapped.",
        "similar": "Tacos, Quesadilla"
    },
    {
        "name": "Pad Thai",
        "country": "Thailand",
        "cuisine": "Thai",
        "meal": "Lunch / Dinner",
        "ingredients": "Rice noodles, tamarind, tofu or shrimp, peanuts and vegetables",
        "description": "A well-known Thai stir-fried noodle dish.",
        "preparation": "Noodles are stir-fried with sauce, vegetables and selected toppings.",
        "similar": "Drunken Noodles, Pad See Ew"
    },
    {
        "name": "Tom Yum",
        "country": "Thailand",
        "cuisine": "Thai",
        "meal": "Lunch / Dinner",
        "ingredients": "Lemongrass, lime, galangal, chilli, mushrooms and optional seafood",
        "description": "A Thai soup known for its sour and spicy flavours.",
        "preparation": "Aromatic herbs are simmered in broth with other ingredients.",
        "similar": "Tom Kha, Hot and Sour Soup"
    },
    {
        "name": "Fried Rice",
        "country": "China",
        "cuisine": "Chinese",
        "meal": "Lunch / Dinner",
        "ingredients": "Cooked rice, vegetables, soy sauce and optional egg",
        "description": "A rice dish stir-fried with vegetables and seasonings.",
        "preparation": "Cooked rice is stir-fried with vegetables and seasonings.",
        "similar": "Yangzhou Fried Rice, Nasi Goreng"
    },
    {
        "name": "Greek Salad",
        "country": "Greece",
        "cuisine": "Greek",
        "meal": "Lunch / Snack",
        "ingredients": "Tomatoes, cucumber, olives, feta cheese and olive oil",
        "description": "A refreshing Greek salad made with fresh vegetables and feta.",
        "preparation": "Chopped vegetables are combined with olives, feta and dressing.",
        "similar": "Mediterranean Salad, Shopska Salad"
    },
    {
        "name": "Hummus",
        "country": "Middle East",
        "cuisine": "Middle Eastern",
        "meal": "Snack",
        "ingredients": "Chickpeas, tahini, lemon, garlic and olive oil",
        "description": "A creamy dip made mainly from chickpeas and tahini.",
        "preparation": "Ingredients are blended until smooth.",
        "similar": "Baba Ganoush, Ful Medames"
    },
    {
        "name": "Croissant",
        "country": "France",
        "cuisine": "French",
        "meal": "Breakfast",
        "ingredients": "Flour, butter, yeast, milk and salt",
        "description": "A buttery, flaky French pastry.",
        "preparation": "Layered dough is shaped and baked until golden.",
        "similar": "Pain au Chocolat, Danish Pastry"
    },
    {
        "name": "Pancakes",
        "country": "International",
        "cuisine": "International",
        "meal": "Breakfast",
        "ingredients": "Flour, milk, eggs, baking powder and sugar",
        "description": "Soft, round cakes cooked on a flat pan.",
        "preparation": "A batter is poured onto a hot pan and cooked on both sides.",
        "similar": "Waffles, Crepes"
    },
    {
        "name": "Falafel",
        "country": "Middle East",
        "cuisine": "Middle Eastern",
        "meal": "Snack / Lunch",
        "ingredients": "Chickpeas or fava beans, herbs, garlic and spices",
        "description": "A popular Middle Eastern dish made from seasoned ground legumes.",
        "preparation": "A seasoned mixture is shaped into balls or patties and cooked.",
        "similar": "Hummus, Ta'ameya"
    }
]


def search_food(query):

    query = query.lower().strip()

    if not query:
        return "Please enter a food name."

    # Check exact names and alternative names.
    for food in FOODS:

        searchable = [
            food["name"].lower()
        ]

        if query in searchable:
            return format_food(food)

        if query in food["name"].lower():
            return format_food(food)

    # Check for close spelling matches.
    names = [food["name"] for food in FOODS]

    matches = difflib.get_close_matches(
        query,
        names,
        n=3,
        cutoff=0.65
    )

    if matches:
        return (
            "I couldn't find an exact match for "
            + query.title()
            + ". Did you mean: "
            + ", ".join(matches)
            + "?"
        )

    return (
        "Sorry! "
        + query.title()
        + " is not in DAYORA's food database yet. "
        + "We can add it to the library."
    )


def format_food(food):

    return f"""
🍽️ {food['name']}

🌍 Country: {food['country']}

🥘 Cuisine: {food['cuisine']}

🕒 Meal: {food['meal']}

🧾 Common Ingredients:
{food['ingredients']}

📖 About This Dish:
{food['description']}

👩‍🍳 How It Is Prepared:
{food['preparation']}

💡 Similar Dishes:
{food['similar']}
"""
