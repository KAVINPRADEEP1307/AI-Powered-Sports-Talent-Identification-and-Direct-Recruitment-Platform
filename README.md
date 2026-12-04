# AI-Powered-Sports-Talent-Identification-and-Direct-Recruitment-Platform
# ⚡ NEXATHLETE AI™ - Portable Setup & Mobile Guide

Welcome to **NEXATHLETE AI™** - Next-Gen Athletic Intelligence & Opportunity Routing Platform.

<<<<<<< HEAD
This guide explains how to copy all project files and run the web application on **any laptop** (Windows, Mac, Linux) and **mobile phone** (iPhone / Android).

---

## 📱 Quick Method 1: Run on Mobile Phones (Same Wi-Fi Network)

If your laptop and mobile phone are connected to the same Wi-Fi network:

1. **Start the server on your laptop**:
   ```bash
   npm run dev -- --host
   ```
2. **Find your Laptop's IP Address**:
   - **Windows**: Open Command Prompt (`cmd`) and type `ipconfig` (Look for `IPv4 Address`, e.g., `192.168.1.15`).
   - **Mac/Linux**: Open Terminal and type `ifconfig` or `ip a`.
3. **Open Mobile Browser**:
   - Open Safari, Chrome, or Edge on your iPhone or Android phone.
   - Type in the address: `http://192.168.1.15:5174` (Replace `192.168.1.15` with your IP address).
4. **Enjoy full NEXATHLETE AI app on your phone!**

---

## 💻 Method 2: Copying & Running on Any Laptop (Windows / Mac / Linux)

To transfer and run this project on another computer:

### Step 1: Copy Project Folder
Copy the entire `sports-talent-router` folder (or zip it) to your USB drive, Google Drive, or transfer it to another computer.

### Step 2: Install Node.js
Ensure Node.js (v18 or higher) is installed on the destination computer from [nodejs.org](https://nodejs.org).

### Step 3: Run Project
Open Terminal / Command Prompt inside the project folder and run:
```bash
# 1. Install dependencies
npm install

# 2. Run the development server accessible to all network devices
npm run dev -- --host
```
Open `http://localhost:5173` in your browser!

---

## 🌐 Method 3: Free 1-Click Online Deployment (Access from Anywhere in the World)

You can host this project online for FREE in under 2 minutes so anyone can open it on their phone from anywhere:

### Using Netlify Drop (Easiest - 30 Seconds):
1. Build the production folder: `npm run build`
2. Open [drop.netlify.com](https://drop.netlify.com) in your browser.
3. Drag and drop the `dist` folder from this project onto the Netlify webpage.
4. You will get a free live URL (e.g., `https://nexathlete-ai.netlify.app`) that works on **all laptops, iPhones, and Android phones worldwide!**

### Using Vercel CLI:
```bash
npx vercel
```

---
=======
>>>>>>> 78559dd4697effe9262716e4b5dc2456f4cc87b8

## 📁 Project Structure Summary
```
sports-talent-router/
├── dist/                    <-- Production build (ready to upload/deploy)
├── src/
│   ├── components/          <-- React UI Portals & AI Studio
│   │   ├── AIAssessmentStudio.jsx
│   │   ├── OpportunityRoutingEngine.jsx
│   │   ├── OriginalDataTester.jsx
│   │   ├── RecruiterPortal.jsx
│   │   ├── NotificationHub.jsx
│   │   ├── PETComparator.jsx
│   │   └── TrialPassModal.jsx
│   ├── data/                <-- Centralized DB & Athletes Data
│   └── App.jsx
├── package.json
└── README.md
```

---
*Powered by NEXATHLETE AI™ Core*
