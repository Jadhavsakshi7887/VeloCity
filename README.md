# 🚦 VeloCity — Real-Time Traffic Intelligence System

**Turning live traffic into actionable insights with AI-powered vehicle detection, tracking, and analytics.**

VeloCity is an AI-powered real-time traffic monitoring system that processes live video streams to detect, track, classify, and count vehicles. It transforms raw traffic footage into structured analytics through computer vision, backend APIs, database storage, and an interactive dashboard.

\<p align="center">
&#x20; \<img src="assets/screenshots/dashboard.png" alt="VeloCity Dashboard" width="100%"/>
\</p>

\<p align="center">
&#x20; \<b>YOLO11 · ByteTrack · OpenCV · FastAPI · PostgreSQL · React\</b>
\</p>

---

## ✨ Key Features

| Feature                    | Description                                                                        |
| -------------------------- | ---------------------------------------------------------------------------------- |
| 🚗 Vehicle Detection       | Detects cars, motorcycles, buses, and trucks using YOLO11.                         |
| 🎯 Object Tracking         | Tracks vehicles using ByteTrack with unique tracking IDs.                          |
| 🔢 Vehicle Counting        | Counts vehicles crossing a predefined virtual line.                                |
| 🎨 Vehicle Color Detection | Estimates the color of detected vehicles.                                          |
| ↕️ Direction Detection     | Identifies upward and downward vehicle movement.                                   |
| 📡 Live Video Streaming    | Processes video streams through FFmpeg and MediaMTX using RTSP.                    |
| ⚡ REST API                 | Sends vehicle events to the FastAPI backend.                                       |
| 🗄️ Database Integration   | Stores vehicle events in PostgreSQL.                                               |
| 📊 Interactive Dashboard   | Visualizes vehicle statistics, distribution, traffic direction, and recent events. |
| 🖥️ One-Click Startup      | Launches the configured application components using a Windows BAT file.           |

## 🖥️ Dashboard Preview

### Main Dashboard



### Vehicle Analytics



### Recent Vehicle Events



> Add your actual dashboard screenshots to `assets/screenshots/` using the filenames shown above.

---

## 🏗️ System Architecture

```text
           LIVE VIDEO SOURCE
                   |
                   v
                FFmpeg
                   |
                   v
               MediaMTX
                   |
                   v
              RTSP STREAM
                   |
                   v
             OpenCV Capture
                   |
                   v
              YOLO11 Detection
                   |
                   v
             ByteTrack Tracking
                   |
                   v
          VEHICLE ANALYTICS ENGINE
             /      |       \
            /       |        \
       Counting   Color   Direction
            \       |        /
             \      |       /
                   |
                   v
             FastAPI Backend
                   |
                   v
              PostgreSQL
                   |
                   v
             React Dashboard
                   |
                   v
           TRAFFIC INSIGHTS
```

## 🛠️ Technology Stack

| Category          | Technologies           |
| ----------------- | ---------------------- |
| Language          | Python                 |
| Object Detection  | YOLO11                 |
| Object Tracking   | ByteTrack              |
| Computer Vision   | OpenCV                 |
| Video Streaming   | FFmpeg, MediaMTX, RTSP |
| Backend           | FastAPI                |
| Database          | PostgreSQL             |
| Frontend          | React, Vite            |
| Visualization     | Recharts               |
| API Communication | REST API               |
| Version Control   | Git, GitHub            |

## 📂 Project Structure

```text
Vehical_Analytics/
│
├── backend/
│   ├── main.py
│   ├── vehicle_counting.py
│   └── api_client.py
│
├── database/
│
├── frontend/
│   ├── package.json
│   └── src/
│
├── assets/
│   └── screenshots/
│       ├── dashboard.png
│       ├── analytics.png
│       └── vehicle-events.png
│
├── venv/
├── start_velocity.bat
├── .gitignore
└── README.md
```

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.10+
- Node.js and npm
- PostgreSQL
- FFmpeg
- MediaMTX
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Jadhavsakshi7887/VeloCity.git
cd Vehical_Analytics
```

### 2. Set Up Python Environment

```bash
python -m venv venv
venv\Scripts\activate
```

Install the required Python dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure PostgreSQL

1. Install and start PostgreSQL.
2. Create the required database and user.
3. Configure your backend database connection using environment variables or your local configuration.
4. Initialize the required database tables using the SQL scripts in the `database` folder.

### 4. Configure Video Streaming

1. Install FFmpeg.
2. Download and configure MediaMTX.
3. Start the MediaMTX RTSP server.
4. Configure your video source to publish to:

```text
rtsp://localhost:8554/traffic
```

### 5. Set Up Frontend

```bash
cd frontend
npm install
```

---

## ▶️ Run the Application

### Option 1: One-Click Startup (Recommended)

VeloCity includes a Windows batch launcher:

**`start_velocity.bat`**

Instead of manually entering multiple commands, simply:

1. Navigate to the project root folder.
2. Double-click `start_velocity.bat`.
3. The configured backend, video streaming, vehicle detection, and frontend processes will start in separate terminal windows.
4. Open the dashboard automatically in your browser.

**Dashboard:** [http://localhost:5173](http://localhost:5173)

> PostgreSQL must be running. FFmpeg and MediaMTX must also be installed and configured. The batch file must contain their correct startup commands and paths.

### Option 2: Manual Startup

Run the following components in separate terminals.

**Backend:**

```bash
cd backend
..\venv\Scripts\activate
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

**Vehicle Detection:**

```bash
cd backend
..\venv\Scripts\activate
python vehicle_counting.py
```

**Frontend:**

```bash
cd frontend
npm run dev
```

Start MediaMTX and FFmpeg according to your video input configuration.

---

## 🌐 Application Endpoints

| Component         | URL                                                      |
| ----------------- | -------------------------------------------------------- |
| Dashboard         | [http://localhost:5173](http://localhost:5173)           |
| FastAPI Backend   | [http://127.0.0.1:8000](http://127.0.0.1:8000)           |
| API Documentation | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| RTSP Stream       | rtsp\://localhost:8554/traffic                           |

## 📊 Dashboard Capabilities

- Total vehicle count.
- Vehicle-wise count for cars, motorcycles, buses, and trucks.
- Vehicle distribution visualization.
- Upward and downward traffic statistics.
- Recent vehicle detection events.
- Vehicle IDs, types, estimated colors, and directions.
- Camera information and event timestamps.
- Automatic dashboard data refresh.

## 🔮 Future Enhancements

- Multi-camera traffic monitoring.
- Vehicle speed estimation.
- Automatic number plate recognition (ANPR).
- Traffic density and congestion analysis.
- Historical traffic reports.
- Downloadable analytics reports.
- Advanced traffic pattern analysis.

## 🎯 Project Goal

The goal of VeloCity is to build an intelligent traffic monitoring platform that converts real-time video streams into meaningful traffic insights using computer vision and modern full-stack technologies.

## 👩‍💻 Author

**Sakshi Jadhav**

GitHub: [@Jadhavsakshi7887](https://github.com/Jadhavsakshi7887)

**Project:** [VeloCity — Real-Time Traffic Intelligence System](https://github.com/Jadhavsakshi7887/VeloCity)

---

\<p align="center">   \<b>🚦 VeloCity — Making Every Movement Count.\</b> \</p>

\<p align="center">   If you find this project interesting, consider giving it a ⭐ on GitHub! \</p>
