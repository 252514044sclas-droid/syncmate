import csv
import os
import time
import firebase_admin
from firebase_admin import credentials, firestore

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRED_PATH = os.path.join(ROOT_DIR, "firebase-credentials.json")
CSV_PATH = os.path.join(ROOT_DIR, "ml", "chennai_rental_dataset.csv")

ROOM_TYPE_MAP = {
    "Shared PG": "Shared Room",
    "Studio": "Entire Studio",
    "1BHK": "Entire Apartment",
    "2BHK": "Private Room",
    "3BHK": "Private Room",
}

DURATIONS = [
    "Immediate Move-in (Available Now)",
    "Summer Sublet (May 15 - Aug 15, 2026)",
    "Fall Semester Sublet (Sep 1 - Dec 20, 2026)",
    "6 Months Flexible",
    "11 Months Standard Lease",
]

AMENITIES_POOL = [
    ["WiFi", "AC", "Washing Machine", "Power Backup"],
    ["WiFi", "AC", "Study Desk", "24/7 Security", "Parking"],
    ["WiFi", "Geyser", "Meals Included", "Laundry"],
    ["WiFi", "AC", "Modular Kitchen", "Gym Access", "Power Backup"],
]

REAL_ROOM_PHOTOS = [
    "https://commons.wikimedia.org/wiki/Special:FilePath/Hostel_accomodation_at_NCR.jpg",
    "https://commons.wikimedia.org/wiki/Special:FilePath/Hostel_Room.jpg",
    "https://commons.wikimedia.org/wiki/Special:FilePath/Hostel_Room_Common_Area.jpg",
    "https://images.unsplash.com/photo-1616594039964-ae9021a400a0?auto=format&fit=crop&w=900&q=80",
    "https://commons.wikimedia.org/wiki/Special:FilePath/Srnivasa_Ramanujan's_bedroom.jpg",
    "https://images.unsplash.com/photo-1598928506311-c55ded91a20c?auto=format&fit=crop&w=900&q=80",
]


def main():
    if not os.path.exists(CRED_PATH):
        raise FileNotFoundError(f"Missing {CRED_PATH}")

    cred = credentials.Certificate(CRED_PATH)
    firebase_admin.initialize_app(cred)
    db = firestore.client()

    selected = []
    seen_keys = set()

    with open(CSV_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["city"] != "Chennai":
                continue
            key = (row["location"], row["room_type"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            selected.append(row)
            if len(selected) >= 3:
                break

    now_ms = int(time.time() * 1000)
    batch = db.batch()

    # Remove any extra rt_listing_4..12 from previous imports
    for extra_idx in range(4, 13):
        batch.delete(db.collection("listings").document(f"rt_listing_{extra_idx}"))

    for idx, row in enumerate(selected):
        doc_id = f"rt_listing_{idx + 1}"
        rent = float(row["monthly_rent_inr"])
        room_raw = row["room_type"]
        room_type = ROOM_TYPE_MAP.get(room_raw, "Private Room")
        city = row["city"]
        location = row["location"]
        bedrooms = int(float(row["bedrooms"]))
        bathrooms = float(row["bathrooms"])
        area = int(float(row["area_sqft"]))
        lease_months = int(float(row["lease_duration_months"]))

        listing_data = {
            "id": doc_id,
            "title": f"{room_raw} near {location}, {city}",
            "address": f"{location}, {city}",
            "priceMonthly": rent,
            "bedrooms": bedrooms,
            "bathrooms": bathrooms,
            "roomType": room_type,
            "isFurnished": True,
            "utilitiesIncluded": idx % 2 == 0,
            "duration": DURATIONS[idx % len(DURATIONS)],
            "description": (
                f"Verified {area} sq.ft {room_raw} in {location}, {city}. "
                f"Ideal for students ({lease_months}-month lease option) with high-speed WiFi and essentials."
            ),
            "imageUrls": [REAL_ROOM_PHOTOS[idx % len(REAL_ROOM_PHOTOS)]],
            "ownerName": "SyncMate Verified Host",
            "ownerEmail": "host@saveetha.com",
            "ownerPhone": "",
            "isVerifiedStudent": True,
            "distanceToCampus": f"{0.4 + (idx % 5) * 0.3:.1f} km",
            "riskScore": 4 + (idx % 9),
            "predictedFairRent": round(rent * 0.96, -2),
            "amenities": AMENITIES_POOL[idx % len(AMENITIES_POOL)],
            "ownerId": "seed_importer",
            "createdAt": now_ms - idx * 60000,
        }
        ref = db.collection("listings").document(doc_id)
        batch.set(ref, listing_data)

    batch.commit()
    print(f"Successfully imported {len(selected)} listings into Firestore 'listings' collection.")


if __name__ == "__main__":
    main()
