import { createBrowserRouter, RouterProvider } from "react-router-dom"
import Dashboard from "./components/Dashboard"
import NewMarketSearch from "./components/NewMarketSearch"
import AgentConversation from "./components/AgentConversation"
import MarketIntelligenceReport from "./components/MarketIntelligenceReport"
import JobEvidence from "./components/JobEvidence"
import Navbar from "./components/Navbar"

const router = createBrowserRouter([
  {
    path: "/",
    element: <Navbar />,
    children: [
      { index: true, element: <Dashboard /> },
      { path: "search", element: <NewMarketSearch /> },
      { path: "conversation/:runId", element: <AgentConversation /> },
      { path: "report/:runId", element: <MarketIntelligenceReport /> },
      { path: "jobs/:runId", element: <JobEvidence /> },
    ],
  },
])

export default function App() {
  return <RouterProvider router={router} />
}
