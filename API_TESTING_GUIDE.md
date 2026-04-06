# Quick API Testing Guide - GaiaGuard Forest Monitoring

## 🚀 Quick Start

**Backend API Docs**: http://127.0.0.1:8000/docs
**Frontend**: http://localhost:8502

---

## 📌 Test Scenarios

### 1️⃣ List All Telangana Forest Regions

**GET** `/forest/regions`

```bash
curl -X GET "http://127.0.0.1:8000/forest/regions"
```

**Expected Response:**

```json
[
  {
    "id": 1,
    "name": "Mulaganda National Forest",
    "center_lat": 17.5,
    "center_lon": 78.5,
    "forest_area_sq_km": 1250.0,
    "description": "Major forest reserve in northern Telangana",
    "is_active": true,
    "created_at": "2024-04-03T..."
  }
  // ... more regions
]
```

---

### 2️⃣ Find Region for a Location

**GET** `/forest/regions/location/17.5/78.5`

```bash
curl -X GET "http://127.0.0.1:8000/forest/regions/location/17.5/78.5"
```

This will return the region that contains the coordinate (17.5°N, 78.5°E).

---

### 3️⃣ Get Seasonal NDVI Thresholds

**GET** `/forest/thresholds`

```bash
curl -X GET "http://127.0.0.1:8000/forest/thresholds"
```

**Expected Response:**

```json
[
  {
    "id": 1,
    "season": "summer",
    "forest_ndvi_min": 0.45,
    "change_threshold": 0.25,
    "confidence_threshold": 0.75,
    "max_days_difference": 3,
    "months": "3,4,5",
    "description": "Summer threshold..."
  }
  // ... monsoon and winter
]
```

---

### 4️⃣ Report a Detected Forest Change

**POST** `/forest/changes`

```bash
curl -X POST "http://127.0.0.1:8000/forest/changes" \
  -H "Content-Type: application/json" \
  -d '{
    "region_id": 1,
    "latitude": 17.51,
    "longitude": 78.51,
    "ndvi_before": 0.65,
    "ndvi_after": 0.35,
    "area_affected_sq_meters": 50000,
    "change_date": "2024-04-03T10:00:00Z",
    "detection_confidence": 0.85,
    "satellite_source": "Sentinel-2"
  }'
```

**What This Does:**

- Creates a forest change record in the database
- Sets status to "DETECTED" (pending admin review)
- Calculates NDVI change automatically
- Stores satellite source and confidence score

---

### 5️⃣ Get Pending Changes for Verification

**GET** `/forest/changes/pending`

```bash
curl -X GET "http://127.0.0.1:8000/forest/changes/pending"
```

Returns all changes with status = "DETECTED" (awaiting admin verification).

---

### 6️⃣ ⚠️ ADMIN VERIFICATION - Mark as ILLEGAL

**POST** `/forest/verify`

```bash
curl -X POST "http://127.0.0.1:8000/forest/verify" \
  -H "Content-Type: application/json" \
  -d '{
    "change_id": 1,
    "admin_id": "admin_001",
    "admin_name": "Rajesh Kumar",
    "is_legal": false,
    "change_type": "illegal_logging",
    "verification_notes": "Clear evidence of unauthorized tree cutting. Trees not authorized for harvest.",
    "alert_channels": "SMS,Email,Fax"
  }'
```

**What This Does:**

- ✅ Update change status to "VERIFIED_ILLEGAL"
- ✅ Create verification record with admin details and evidence notes
- ✅ Set alert_channels for notification system
- 📱 **Trigger alerts** to all recipients in that region (coming in Phase 2)

---

### 7️⃣ OR Mark as LEGAL

```bash
curl -X POST "http://127.0.0.1:8000/forest/verify" \
  -H "Content-Type: application/json" \
  -d '{
    "change_id": 2,
    "admin_id": "admin_001",
    "admin_name": "Rajesh Kumar",
    "is_legal": true,
    "change_type": "approved_forest_clearing",
    "verification_notes": "Government-approved land clearing for reservoir construction",
    "alert_channels": "Email"
  }'
```

When `is_legal=true`: No alerts are sent.

---

### 8️⃣ List Alert Recipients for a Region

**GET** `/forest/recipients/{region_id}`

```bash
curl -X GET "http://127.0.0.1:8000/forest/recipients/1"
```

**Expected Response:**

```json
[
  {
    "id": 1,
    "region_id": 1,
    "name": "Regional Forest Officer",
    "organization": "Forest Department, Telangana",
    "role": "Forest Officer",
    "phone": "+91-40-23450000",
    "email": "rfo.muluganda@forests.telangana.gov.in",
    "fax": "+91-40-23451234",
    "is_active": true,
    "created_at": "2024-04-03T..."
  }
  // ... more recipients
]
```

---

### 9️⃣ Add New Alert Recipient

**POST** `/forest/recipients`

```bash
curl -X POST "http://127.0.0.1:8000/forest/recipients" \
  -H "Content-Type: application/json" \
  -d '{
    "region_id": 1,
    "name": "District Collector",
    "organization": "District Administration",
    "role": "Government Officer",
    "phone": "+91-40-23999999",
    "email": "dc.district@admin.telangana.gov.in",
    "fax": "+91-40-23999998"
  }'
```

---

## 🧪 Complete Test Workflow

### Step 1: Get Available Regions

```bash
curl -X GET "http://127.0.0.1:8000/forest/regions"
# Note down a region_id (e.g., 1)
```

### Step 2: Report a Forest Change

```bash
curl -X POST "http://127.0.0.1:8000/forest/changes" \
  -H "Content-Type: application/json" \
  -d '{
    "region_id": 1,
    "latitude": 17.51,
    "longitude": 78.51,
    "ndvi_before": 0.65,
    "ndvi_after": 0.20,
    "area_affected_sq_meters": 100000,
    "change_date": "2024-04-03T10:00:00Z",
    "detection_confidence": 0.92
  }'
# Note down the change_id from response
```

### Step 3: View Pending Changes

```bash
curl -X GET "http://127.0.0.1:8000/forest/changes/pending"
# Verify your change appears here
```

### Step 4: Verify as Illegal (Trigger Alerts)

```bash
curl -X POST "http://127.0.0.1:8000/forest/verify" \
  -H "Content-Type: application/json" \
  -d '{
    "change_id": YOUR_CHANGE_ID,
    "admin_id": "admin_001",
    "admin_name": "Admin User",
    "is_legal": false,
    "change_type": "illegal_logging",
    "verification_notes": "Suspicious forest loss detected"
  }'
```

### Step 5: Check Recipients (Who Gets Alerts)

```bash
curl -X GET "http://127.0.0.1:8000/forest/recipients/1"
# These are the people/organizations who will receive alerts
```

---

## 📊 Data Flow

```
Satellite Data (GEE)
    ↓
Detect Forest Change (NDVI Drop)
    ↓
Save to ForestChange table (status: DETECTED)
    ↓
Admin Reviews in Dashboard
    ↓
Admin Verifies (Legal/Illegal)
    ↓
If ILLEGAL → Fetch Recipients → Send Alerts (SMS, Email, Fax)
If LEGAL → Log & Archive
```

---

## 🎯 Key Features

✅ **Region-based monitoring** - Only Telangana forest regions
✅ **GeoJSON boundaries** - Accurate polygon detection
✅ **Confidence scores** - Know how confident the detection is
✅ **Seasonal thresholds** - Different NDVI cutoffs for summer/monsoon/winter
✅ **Admin verification** - Manual approval before alerts
✅ **Recipient management** - Different receivers per region
✅ **Multi-channel alerts** - SMS, Email, Fax support (being implemented)

---

## 🔧 Troubleshooting

**Q: "Region not found" when querying location**

- Check if coordinates fall within any region's GeoJSON polygon
- Use Swagger UI to visualize bounds

**Q: Change detection confidence too low**

- Verify NDVI values before/after are realistic (0-1 scale)
- Check satellite source and image quality

**Q: No recipients returned for region**

- Ensure recipients were created for that region_id
- Check if recipients are marked `is_active = true`

---

## 📱 Phase 2 Coming Soon

- ✉️ Email alerts with satellite imagery
- 📞 SMS alerts via Twilio
- 📠 Fax integration
- 🖼️ Photo/evidence upload with verification
- 📊 Admin dashboard with maps
- 🔐 Admin authentication & authorization

---

Happy Testing! 🌳🛰️
