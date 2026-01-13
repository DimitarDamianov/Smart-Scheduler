# Smart Scheduler

A voice-enabled smart calendar application that integrates with Google Calendar and uses natural language processing to schedule events.

## Features

- **Voice Recognition**: Speak your events naturally using your microphone
- **Natural Language Processing**: Parse event descriptions like "Meeting tomorrow at 2 PM for 1 hour"
- **Google Calendar Integration**: Sync with your Google Calendar
- **Smart Scheduling**: Automatically finds available time slots and avoids conflicts
- **Calendar View**: Visual calendar interface showing your events
- **Real-time Updates**: Events appear immediately after scheduling

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Google Calendar API Setup

1. Go to the [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Google Calendar API
4. Create credentials (OAuth 2.0 Client ID)
5. Download the credentials JSON file
6. Rename it to `credentials.json` and place it in the project root

### 3. First Run Authentication

Run the application for the first time:

```bash
python main.py
```

This will:
- Open a browser window for Google OAuth authentication
- Create a `token.pickle` file with your authentication tokens
- Start the FastAPI server

### 4. Access the Application

Open your browser and go to: `http://localhost:8000`

## Usage

### Voice Input
1. Click the "Click to Speak" button
2. Speak your event naturally (e.g., "Dentist appointment next Friday at 10 AM")
3. The text will appear in the input field
4. Click "Schedule Event" to add it to your calendar

### Text Input
1. Type your event description in the text area
2. Optionally adjust the duration
3. Click "Schedule Event"

### Calendar View
- Navigate between months using the arrow buttons
- Events are displayed as blue dots on the calendar
- Today's date is highlighted in blue
- View upcoming events in the sidebar

## API Endpoints

- `GET /` - Main application interface
- `POST /nlp_schedule` - Schedule an event using natural language
- `GET /events` - Get upcoming events from Google Calendar

## Technical Details

- **Backend**: FastAPI with Python
- **Frontend**: HTML, CSS, JavaScript with Bootstrap
- **Calendar API**: Google Calendar API
- **NLP**: dateparser library for natural language date parsing
- **Voice Recognition**: Web Speech API

## File Structure

```
smart-scheduler/
├── main.py              # FastAPI application
├── calendar_utils.py    # Google Calendar integration
├── parser.py           # Natural language parsing utilities
├── scheduler.py        # Smart scheduling logic
├── requirements.txt    # Python dependencies
├── credentials.json    # Google API credentials (you need to add this)
├── token.pickle       # Authentication tokens (auto-generated)
└── Static/
    └── index.html     # Web interface
```

## Troubleshooting

### Voice Recognition Not Working
- Make sure you're using a modern browser (Chrome, Firefox, Safari)
- Check that your microphone permissions are enabled
- Try refreshing the page

### Google Calendar Authentication Issues
- Delete `token.pickle` and restart the application
- Make sure `credentials.json` is in the correct location
- Verify that Google Calendar API is enabled in your Google Cloud project

### Events Not Appearing
- Check that the Google Calendar API has proper permissions
- Verify your internet connection
- Check the browser console for any JavaScript errors 