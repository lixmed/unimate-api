# UniMate — Frontend

The web app for **UniMate**, an AI-powered student housing platform for Egypt. Students search for flats, fill in a profile, and see the flats that fit them best. Landlords list flats and follow their bookings.

Built with **React 18**, **TypeScript**, **Vite**, and **Tailwind CSS**.

> UniMate is a group graduation project at Fayoum University. The frontend was built by **Abdullah Mohamed Megahed**, **Eslam Hani Abdelhamed**, and **Mohamed Ahmed Elsayed**, and is shared here with the AI service from the same project. See [Team](#team).

## Pages

| Route | Page | What it does |
|---|---|---|
| `/` | `Home` | Search bar, featured and latest flats |
| `/houses` | `Houses` | Browse and filter flats, and see AI matches |
| `/house/:id` | `HouseDetail` | Photos, rooms and beds, booking, reporting |
| `/matching` | `Matching` | Student profile: budget, sleep habits, hometown, faculty |
| `/profile` | `Profile` | Account details, bookings, reports |
| `/complete-profile` | `CompleteProfile` | Landlord profile |
| `/dashboard` | `Dashboard` | Landlord's flats, bookings, and statistics |
| `/add-house` | `AddHouse` | Add or edit a flat with its rooms and photos |
| `/subscription` | `Subscription` | Landlord plans |
| `/admin` | `Admin` | Users, bookings, reports, and bans |
| `/login`, `/signup`, `/forgot-password`, `/reset-password` | | Accounts |

## How matching reaches the screen

```
Matching page ──▶ POST /api/Student/CompleteProfile      save the student's profile
Houses page   ──▶ GET  /api/Matching/roommate            ask for matching flats
                       ASP.NET Core backend ──▶ FastAPI + XGBoost scoring service
```

The app talks to the team's ASP.NET Core backend. It does not call the Django API in [`../backend`](../backend), which is a separate backend around the same scoring service.

## Run locally

```bash
cd frontend
npm install
cp .env.example .env
npm run dev          # http://localhost:3000
```

The deployed backend accepts requests from `http://localhost:3000`, so the development server uses that port. Flats are shown after signing in.

| Command | What it does |
|---|---|
| `npm run dev` | Development server |
| `npm run typecheck` | TypeScript check |
| `npm run format` | Format the code with Prettier |
| `npm run build` | Production build in `dist/` |
| `npm run preview` | Serve the production build |

| Setting in `.env` | Meaning |
|---|---|
| `VITE_SERVER_URL` | Address of the ASP.NET Core backend |
| `VITE_STRIPE_PUBLISHABLE_KEY` | Stripe publishable key; card payments stay off without it |

## Structure

```
frontend/
├── index.html
├── src/
│   ├── main.tsx              # entry point
│   ├── index.css             # Tailwind and theme colors
│   ├── assets/               # logo and hero image
│   └── app/
│       ├── App.tsx           # auth provider, router, notifications
│       ├── pages/            # one file per page
│       ├── components/       # navbar, layout, flat card, payment window
│       │   └── ui/           # shadcn/ui building blocks
│       └── utils/
│           ├── api.ts        # requests, login token, errors
│           ├── AuthContext.tsx   # signed-in user
│           ├── config.ts     # settings from .env
│           ├── mockData.ts   # sample data types
│           └── routes.tsx    # page addresses
└── vercel.json               # sends every address to the app
```

## Team

- **Frontend:** Abdullah Mohamed Megahed, Eslam Hani Abdelhamed, Mohamed Ahmed Elsayed
- **AI matching:** Ahmed Mohamed Abdelrahman, Omar Ahmed Almahdy

The first version of the UI was exported from the team's [Figma design](https://www.figma.com/design/ktqIK0XYZPqRKOGgRaBILI/Unimate-Student-Housing-Website--Community-). UI components come from [shadcn/ui](https://ui.shadcn.com/) (MIT) and photos from [Unsplash](https://unsplash.com/license). See [ATTRIBUTIONS.md](ATTRIBUTIONS.md).
