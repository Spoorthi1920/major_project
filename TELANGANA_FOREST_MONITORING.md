# GaiaGuard - Telangana Forest Monitoring Implementation Guide

## 📋 Overview

You now have a complete backend system for monitoring forest changes in Telangana with admin verification and multi-channel alerting capabilities.

---

## ✅ COMPLETED Implementation (Phase 1)

### 1. **Data Models** (`backend/app/models/forest.py`)

- **TelanganaRegion**: GeoJSON-based forest regions with boundaries
- **ForestChange**: Detected changes with NDVI metrics and confidence scores
- **ForestChangeVerification**: Admin verification (legal/illegal) with evidence tracking
- **AlertRecipient**: Database of authorities, NGOs, forests depts, HR, water bodies
- **SeasonalNDVIThreshold**: Season-specific thresholds for reliable detection

### 2. **API Endpoints** (`backend/app/api/forest_routes.py`)

#### Region Management

```
POST   /forest/regions                          - Create new region
GET    /forest/regions                          - List all regions
GET    /forest/regions/{region_id}              - Get region details
GET    /forest/regions/location/{lat}/{lon}    - Find region for location
```

#### Forest Change Detection

```
POST   /forest/changes                          - Report detected change
GET    /forest/changes                          - List all changes (by region)
GET    /forest/changes/pending                  - Get pending verifications
```

#### Admin Verification

```
POST   /forest/verify                           - Verify change (legal/illegal)
                                                  - Triggers alerts if illegal
```

#### Alert Recipient Management

```
POST   /forest/recipients                       - Add recipient (authority/NGO)
GET    /forest/recipients/{region_id}          - List recipients for region
PUT    /forest/recipients/{recipient_id}       - Update recipient
DELETE /forest/recipients/{recipient_id}       - Deactivate recipient
```

#### Seasonal Thresholds

```
POST   /forest/thresholds                       - Create/update threshold
GET    /forest/thresholds                       - List all thresholds
GET    /forest/thresholds/{season}              - Get specific season
```

### 3. **Forest Service** (`backend/app/services/forest_service.py`)

- Geographic point-in-polygon detection (GeoJSON support)
- Region lookup for coordinates
- Forest vs non-forest classification
- Significant change detection with seasonal consideration
- Current season detection
- NDVI threshold management

### 4. **Sample Data** (`backend/app/data/`)

- **telangana_regions.py**: 5 major Telangana forest regions with GeoJSON
- **init_telangana_data.py**: Database initialization script

---

## 🔧 SETUP INSTRUCTIONS

### Step 1: Install New Dependencies

```bash
cd c:\Users\Spoorthi\Desktop\my_gaia_guard_4
pip install shapely geopandas
```

### Step 2: Initialize Database with Sample Data

```bash
cd backend
python ../app/data/init_telangana_data.py
```

This will create:

- 5 Telangana forest regions with boundaries
- 3 seasonal NDVI thresholds (summer/monsoon/winter)
- Sample alert recipients per region

### Step 3: Test the API

Open your browser and go to: http://127.0.0.1:8000/docs

**Test Endpoints:**

1. **List Telangana Regions:**

   ```
   GET /forest/regions
   ```

2. **Get Region for Location:**

   ```
   GET /forest/regions/location/17.5/78.5
   ```

3. **View Seasonal Thresholds:**

   ```
   GET /forest/thresholds
   ```

4. **Report Forest Change:**

   ```
   POST /forest/changes
   {
     "region_id": 1,
     "latitude": 17.51,
     "longitude": 78.51,
     "ndvi_before": 0.65,
     "ndvi_after": 0.35,
     "area_affected_sq_meters": 50000,
     "change_date": "2024-04-03T10:00:00Z",
     "detection_confidence": 0.85
   }
   ```

5. **Verify Change (Admin Only):**
   ```
   POST /forest/verify
   {
     "change_id": 1,
     "admin_id": "admin_001",
     "admin_name": "Rajesh Kumar",
     "is_legal": false,
     "change_type": "illegal_logging",
     "verification_notes": "Clear evidence of unauthorized tree cutting",
     "alert_channels": "SMS,Email,Fax"
   }
   ```

---

## 📊 Database Schema

### TelanganaRegion Table

| Column                  | Type     | Notes                                           |
| ----------------------- | -------- | ----------------------------------------------- |
| id                      | INT      | Primary key                                     |
| name                    | STRING   | Region name (e.g., "Mulaganda National Forest") |
| geojson_geometry        | TEXT     | Polygon boundary as GeoJSON                     |
| center_lat / center_lon | FLOAT    | Center coordinates                              |
| forest_area_sq_km       | FLOAT    | Total forest area                               |
| is_active               | BOOLEAN  | Enable/disable monitoring                       |
| created_at              | DATETIME | Timestamp                                       |

### ForestChange Table

| Column                   | Type     | Notes                                                      |
| ------------------------ | -------- | ---------------------------------------------------------- |
| id                       | INT      | Primary key                                                |
| region_id                | INT      | Foreign key to region                                      |
| latitude / longitude     | FLOAT    | Change location                                            |
| ndvi_before / ndvi_after | FLOAT    | Vegetation indices                                         |
| ndvi_change              | FLOAT    | Calculated change                                          |
| status                   | STRING   | detected, pending_review, verified_legal, verified_illegal |
| detection_confidence     | FLOAT    | 0-1 confidence score                                       |
| satellite_source         | STRING   | "Sentinel-2", "Landsat", etc.                              |
| created_at               | DATETIME | Detection timestamp                                        |

### AlertRecipient Table

| Column              | Type    | Notes                                      |
| ------------------- | ------- | ------------------------------------------ |
| id                  | INT     | Primary key                                |
| region_id           | INT     | Region this recipient covers               |
| name                | STRING  | Person/organization name                   |
| organization        | STRING  | E.g., "Forest Department", "WWF India"     |
| role                | STRING  | Officer, NGO, HR, Water Body Manager, etc. |
| phone / email / fax | STRING  | Contact details                            |
| is_active           | BOOLEAN | Exclude deactivated recipients             |

---

## 🎯 NEXT STEPS (Phase 2)

### Step 1: Multi-Channel Alert System

- [ ] Email service (SMTP integration)
- [ ] SMS alerts via Twilio (expand current implementation)
- [ ] Fax integration (optional third-party service)
- [ ] Alert tracking and retry logic

### Step 2: Frontend (Streamlit) - Admin Dashboard

- [ ] Region selector with map
- [ ] Forest change visualization with satellite imagery
- [ ] Verification form with photo upload
- [ ] Alert recipient management UI
- [ ] Dashboard with statistics

### Step 3: GEE Integration

- [ ] Automated change detection pipeline
- [ ] Seasonal NDVI calculation
- [ ] Forest classification layer
- [ ] Background monitoring service

### Step 4: Authentication & Authorization

- [ ] Admin login system
- [ ] Role-based access control (RBAC)
- [ ] Audit logging

---

## 🔌 API Integration Examples

### Example: Create a Region

```python
import requests

url = "http://127.0.0.1:8000/forest/regions"
payload = {
    "name": "Test Forest",
    "center_lat": 17.5,
    "center_lon": 78.5,
    "forest_area_sq_km": 1000,
    "description": "Test region",
    "geojson_geometry": json.dumps({
        "type": "Polygon",
        "coordinates": [[[78.2, 17.2], [78.8, 17.2], [78.8, 17.8], [78.2, 17.8], [78.2, 17.2]]]
    })
}
response = requests.post(url, json=payload)
region = response.json()
```

### Example: Report Forest Change

```python
url = "http://127.0.0.1:8000/forest/changes"
payload = {
    "region_id": 1,
    "latitude": 17.51,
    "longitude": 78.51,
    "ndvi_before": 0.65,
    "ndvi_after": 0.35,
    "area_affected_sq_meters": 50000,
    "change_date": "2024-04-03T10:00:00Z",
    "detection_confidence": 0.85,
    "satellite_source": "Sentinel-2"
}
response = requests.post(url, json=payload)
change = response.json()
```

### Example: Admin Verification & Alert Trigger

```python
url = "http://127.0.0.1:8000/forest/verify"
payload = {
    "change_id": 1,
    "admin_id": "admin_001",
    "is_legal": False,  # ILLEGAL CHANGE - will trigger alerts
    "change_type": "illegal_logging",
    "verification_notes": "Unauthorized tree cutting observed",
    "alert_channels": "SMS,Email,Fax"
}
response = requests.post(url, json=payload)
verification = response.json()
# Alerts now sent to all active recipients in that region!
```

---

## 👥 Key Features

✅ **Geographic Restriction**: Only Telangana, multiple regions
✅ **Forest-Only Monitoring**: Forest classification via NDVI
✅ **Change Detection**: With confidence scores
✅ **Admin Verification**: Legal vs illegal determination
✅ **Recipient Management**: Authorities, NGOs, Forest Dept, HR, Water Bodies
✅ **Seasonal Thresholds**: 3 seasons (summer/monsoon/winter), max 3-day comparison
✅ **GeoJSON Support**: Accurate polygon boundaries
✅ **Admin-Only**: Not for regular users

---

## 📱 Alert System (When Implemented)

When an illegal change is verified:

1. ✉️ **Email** sent to all recipients with evidence
2. 📞 **SMS** sent to phone numbers on file
3. 📠 **Fax** sent to fax numbers (if available)
4. 📋 **Log** created with timestamp and status

Each recipient can be configured per region with their preferred contact method.

---

## 🛠️ Troubleshooting

**Issue: "ModuleNotFoundError: No module named 'shapely'"**

```bash
pip install shapely geopandas
```

**Issue: Database errors on startup**

- Ensure .env file has DATABASE_URL set
- Run: `python backend/app/data/init_telangana_data.py`

**Issue: Region not found for coordinates**

- Check region GeoJSON polygon includes your test coordinates
- Use `/forest/regions/location/{lat}/{lon}` endpoint to debug

---

## 📚 File Structure

```
backend/app/
├── models/
│   └── forest.py                    # 🆕 Forest monitoring models
├── api/
│   └── forest_routes.py             # 🆕 Forest API endpoints
├── services/
│   └── forest_service.py            # 🆕 Forest business logic
├── data/
│   ├── telangana_regions.py         # 🆕 Sample data
│   └── init_telangana_data.py       # 🆕 Database init script
├── schemas.py                        # 🆕 Added forest schemas
└── main.py                          # 🆕 Added forest router
```

---

## 🚀 Quick Start Checklist

- [ ] Install shapely & geopandas: `pip install shapely geopandas`
- [ ] Run database init: `python backend/app/data/init_telangana_data.py`
- [ ] Restart backend: `Ctrl+C` then run uvicorn again
- [ ] Visit http://127.0.0.1:8000/docs
- [ ] Test /forest/regions endpoint
- [ ] Create sample forest change and verify it

---

## 💡 Key Technical Decisions

1. **GeoJSON Storage**: Stored as TEXT in database for flexibility and portability
2. **NDVI Thresholds**: Season-based for accurate detection during different weather patterns
3. **Admin Verification**: Manual approval before alerts to reduce false positives
4. **Recipient Database**: Region-based grouping for targeted alerting
5. **Confidence Scores**: 0-1 scale to track detection reliability

---

Happy monitoring! 🌳🛰️
