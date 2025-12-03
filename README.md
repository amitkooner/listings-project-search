# 🏠 Listings Project Search

A Streamlit web app to search and filter rental listings from [Listings Project](https://www.listingsproject.com/) with advanced filtering and price comparison tools.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Features

- **🏙️ Multiple Cities & Regions** - NYC, Hudson Valley, LA, SF, and 25+ more locations
- **📍 Neighborhood Filtering** - Pre-populated lists organized by borough/area
- **📅 Flexible Date Matching** - Separate start/end date tolerances (±0 to ±14 days)
- **💰 Price Comparison** - See $/day, $/month, and total cost side-by-side
- **🔍 Smart Filtering** - Shows matching listings first, excluded listings below with reasons
- **🐾 Pet-Friendly Filter** - Find places that allow pets

## 📸 Screenshot

```
┌─────────────────────────────────────────────────────────────────────┐
│  🏠 Listings Project Search                                          │
├─────────────────────────────────────────────────────────────────────┤
│  SIDEBAR                      │  RESULTS                            │
│  ───────                      │  ────────                           │
│  City: [Hudson Valley ▼]      │  ✅ Matching Listings               │
│  Type: [All Types ▼]          │                                     │
│                               │  ┌─────────────┬──────┬───────────┐ │
│  📍 Neighborhoods             │  │ Location    │$/Day │ Total     │ │
│  [Hudson Valley ▼]            │  ├─────────────┼──────┼───────────┤ │
│                               │  │ Kingston    │ $45  │ $10,935   │ │
│  📅 Date Range                │  │ Hudson      │ $30  │ $6,360    │ │
│  Start: [Dec 9, 2025]         │  └─────────────┴──────┴───────────┘ │
│  End: [Mar 2, 2026]           │                                     │
│                               │  ❌ Excluded Listings               │
│  Date Flexibility             │  ┌─────────────────────────────────┐│
│  Start ± [3] End ± [3]        │  │ ~~Cold Spring~~ ⚠️ Ends 85 days ││
│                               │  │ too late                        ││
│  💰 Max: [$5000/mo]           │  └─────────────────────────────────┘│
│                               │                                     │
│  [🔍 Search Listings]         │                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## 🚀 Live Demo

👉 **[Try it live on Streamlit Cloud](https://listings-project-search.streamlit.app)** *(link will be active after deployment)*

## 🛠️ Installation

### Option 1: Run Locally

```bash
# Clone the repository
git clone https://github.com/amitkooner/listings-project-search.git
cd listings-project-search

# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

### Option 2: Deploy to Streamlit Cloud

1. Fork this repository
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub account
4. Select this repository and `app.py`
5. Click Deploy!

## 📊 Price Breakdown Explained

| Column | Description |
|--------|-------------|
| **$/Day** | Daily rate - best for comparing listings of different durations |
| **$/Month** | Monthly rate (calculated from daily/weekly if needed) |
| **Total** | Estimated total = daily rate × listing duration |

## 🔧 How It Works

1. **Scrapes** listings from Listings Project's public pages
2. **Parses** prices, dates, locations, and amenities from listing text
3. **Filters** based on your criteria with smart date matching
4. **Displays** matching listings first, then excluded ones with explanations

## 📅 Note on Listings

**Listings Project updates every Wednesday morning** with new listings. Run your search Wednesday afternoon or later for the freshest results!

## 🗺️ Supported Regions

<details>
<summary>Click to see all 28 supported regions</summary>

**US East Coast**
- New York City
- Hudson Valley / Upstate NY
- Long Island
- Westchester
- New Jersey
- Connecticut
- Boston / Massachusetts
- Philadelphia
- Washington DC Area
- Rhode Island

**US South & Midwest**
- Miami
- Nashville
- New Orleans
- Raleigh
- Chicago

**US West Coast**
- Los Angeles Area
- San Francisco Bay Area
- Seattle
- Portland, OR
- Austin / Texas
- Denver / Colorado

**International**
- London
- Berlin
- Paris
- Amsterdam
- Barcelona
- Lisbon
- Greece
- Mexico City

</details>

## 🤝 Contributing

Contributions are welcome! Feel free to:
- Report bugs
- Suggest new features
- Add support for more cities/neighborhoods
- Improve parsing accuracy

## 📄 License

MIT License - feel free to use and modify!

## 🙏 Acknowledgments

- [Listings Project](https://www.listingsproject.com/) for creating a great community resource
- Built with [Streamlit](https://streamlit.io/)

---

*Built with ❤️ for apartment hunters everywhere*
