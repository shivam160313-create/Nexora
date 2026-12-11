import { Navigate, Route, Routes } from 'react-router-dom'

import { AppShell } from './components/layout/AppShell'
import DashboardPage from './pages/DashboardPage'
import ChatPage from './pages/ChatPage'
import VoicePage from './pages/VoicePage'
import ResourcesPage from './pages/ResourcesPage'
import PlannerPage from './pages/PlannerPage'
import TerraformPage from './pages/TerraformPage'
import DeploymentsPage from './pages/DeploymentsPage'
import SecurityPage from './pages/SecurityPage'
import CostsPage from './pages/CostsPage'
import AuditLogsPage from './pages/AuditLogsPage'
import SettingsPage from './pages/SettingsPage'

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />

        <Route path="/chat" element={<ChatPage />} />
        <Route path="/chat/:conversationId" element={<ChatPage />} />

        <Route path="/voice" element={<VoicePage />} />
        <Route path="/resources" element={<ResourcesPage />} />
        <Route path="/planner" element={<PlannerPage />} />
        <Route path="/terraform" element={<TerraformPage />} />
        <Route path="/deployments" element={<DeploymentsPage />} />
        <Route path="/security" element={<SecurityPage />} />
        <Route path="/costs" element={<CostsPage />} />
        <Route path="/logs" element={<AuditLogsPage />} />
        <Route path="/settings" element={<SettingsPage />} />

        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Route>
    </Routes>
  )
}
