# Campus Rooms Frontend

React and Vite frontend for the Campus Room Booking System.

## Run locally

Start the API Gateway and required backend services first, then run:

```powershell
npm install
npm run dev
```

Vite prints the local URL, usually `http://localhost:5173`. The frontend uses
`http://127.0.0.1:8080` as the API Gateway by default. Set
`VITE_API_BASE_URL` in the local environment when the gateway uses another URL.

## Features

- Register and log in through the API Gateway.
- Browse active rooms.
- Check a room/date/time availability.
- Create bookings, view personal booking history, edit pending booking purpose,
  and cancel eligible bookings.
- Keep the JWT in React memory only; it is not persisted to local storage.

Booking actions require an explicit user interaction in the interface.
