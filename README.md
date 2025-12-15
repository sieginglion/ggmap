# Google Maps Restaurant Finder

This script finds the best-rated restaurants near a specific location using the Google Maps API.

## 1. Get a Google Maps API Key

To use this script, you need an API key from Google Cloud Platform (GCP).

1.  **Go to the Google Cloud Console**: [https://console.cloud.google.com/](https://console.cloud.google.com/)
2.  **Create a Project**: Click the project dropdown at the top and select "New Project". Give it a name (e.g., "RestaurantFinder").
3.  **Enable APIs**:
    *   Go to **"APIs & Services" > "Library"**.
    *   Search for **"Places API (New)"** (or "Places API" then look for the "Try the new Places API" or ensure you are using the V1 capable credentials, but usually just enabling **"Places API"** and **"Places API (New)"** covers it. Look specifically for **"Places API (New)"** in the list).
    *   Search for **"Maps JavaScript API"** and click **Enable** (for the map visualization).
    *   Search for **"Geocoding API"** and click **Enable**.
    *   *(Note: You must enable billing for the project, but Google provides a free monthly tier that usually covers personal testing).*
4.  **Create Credentials**:
    *   Go to **"APIs & Services" > "Credentials"**.
    *   Click **"Create Credentials"** > **"API key"**.
    *   **Copy the generated key**.

## 2. Setup

### Install Dependencies
You need `requests` and `python-dotenv`.
```bash
pip install requests python-dotenv
```

### Set Environment Variable
Create a file named `.env` in the same directory and add your key:
```bash
GOOGLE_MAPS_API_KEY=YOUR_PASTED_API_KEY_HERE
```

## 3. Run the Script

```bash
python3 find_restaurants.py
```