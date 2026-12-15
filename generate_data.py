import json
import os
import random

os.makedirs("data", exist_ok=True)

categories = ["South Indian", "North Indian", "Chinese", "Continental"]
allergens = ["none", "none", "nuts", "dairy", "gluten"]
names = [
    "Dosa", "Biryani", "Noodles", "Paneer Tikka", "Pasta",
    "Idli", "Fried Rice", "Curry", "Wrap", "Soup"
]

dataset = []
for i in range(1, 101):
    dataset.append({
        "item_id": f"ITEM{i:03d}",
        "dish_name": f"Special {random.choice(names)} #{i}",
        "cuisine": random.choice(categories),
        "veg": random.choice(["Yes", "No"]),
        "spice_level": random.randint(1, 5),
        "price": random.choice([80, 120, 150, 200, 250, 320, 450, 600]),
        "allergens": random.choice(allergens),
    })

with open("data/dataset.json", "w", encoding="utf-8") as f:
    json.dump(dataset, f, indent=2)

print("Success! Created 100 records in data/dataset.json")
