# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities
- Manage school announcements shown as banners on the home page

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| GET    | `/announcements`                                                  | Get the announcements that are currently visible to everyone        |
| GET    | `/announcements/all?teacher_username=mchen`                       | Get every announcement, including scheduled and expired ones        |
| POST   | `/announcements?teacher_username=mchen`                           | Create an announcement from a JSON body                             |
| PUT    | `/announcements/{announcement_id}?teacher_username=mchen`         | Replace the details of an existing announcement                     |
| DELETE | `/announcements/{announcement_id}?teacher_username=mchen`         | Delete an announcement                                              |

The announcement endpoints that change data require `teacher_username` to match a
known teacher account. The JSON body accepts `title`, `message`, an optional
`start_date`, and a required `expiration_date` (ISO 8601 timestamps).

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

3. **Announcements** - Uses a generated identifier:
   - Title and message
   - Optional start date and required expiration date
   - Author, created and updated timestamps

All data is stored in memory, which means data will be reset when the server restarts.
