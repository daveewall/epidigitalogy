# Epidigitalogy Modern - Frontend

React + TypeScript frontend for the security monitoring dashboard.

## Features

- **Dashboard**: Overview of security events with charts and statistics
- **Events**: Detailed view of security events with filtering
- **Hosts**: List of managed hosts with search functionality  
- **Groups**: Event grouping and management
- **Authentication**: JWT-based login system

## Tech Stack

- React 18 with TypeScript
- Recharts for data visualization
- D3.js for advanced visualizations
- Axios for API communication
- React Router for navigation
- Create React App for build tooling

## Getting Started

### Prerequisites

- Node.js 16+ and npm

### Installation

1. Install dependencies:
```bash
npm install
```

2. Start the development server:
```bash
npm start
```

The application will open at [http://localhost:3000](http://localhost:3000)

### Environment Variables

Create a `.env` file in the frontend directory:

```
REACT_APP_API_URL=http://localhost:8000
```

## Project Structure

```
src/
├── components/          # React components
│   ├── Dashboard.tsx   # Main dashboard with charts
│   ├── Events.tsx      # Events table with filtering
│   ├── Hosts.tsx       # Hosts management
│   ├── Groups.tsx      # Event groups
│   └── Login.tsx       # Authentication
├── App.tsx             # Main app component with routing
├── App.css             # Global styles
├── index.tsx           # App entry point
└── api.ts              # API client configuration
```

## API Integration

The frontend connects to the FastAPI backend through:

- **Proxy**: Requests to `/api/*` are proxied to `http://localhost:8000`
- **Authentication**: JWT tokens are automatically included in requests
- **Error Handling**: 401 responses redirect to login page

## Development

### Available Scripts

- `npm start` - Start development server
- `npm run build` - Build for production
- `npm test` - Run tests
- `npm run eject` - Eject from Create React App

### Code Style

The project uses TypeScript for type safety and includes ESLint configuration for code quality.

## Deployment

1. Build the application:
```bash
npm run build
```

2. Serve the built files from the `build/` directory

The application is configured to proxy API requests to the backend server, making it easy to deploy alongside the FastAPI backend.