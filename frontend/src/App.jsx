import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import MainLayout from "./layouts/MainLayout";
import DashboardPage from "./pages/DashboardPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import IssuesPage from "./pages/IssuesPage";
import KnowledgePage from "./pages/KnowledgePage";
import LoginPage from "./pages/LoginPage";
import OwnershipPage from "./pages/OwnershipPage";
import PRDWorkspacePage from "./pages/PRDWorkspacePage";
import RegisterPage from "./pages/RegisterPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import WorkspacePage from "./pages/WorkspacePage";

function PlaceholderModule({ title }) {
  return (
    <div className="bg-white p-8 rounded-xl border">
      <h3 className="text-lg font-semibold">{title}</h3>
      <p className="text-slate-500 mt-2 text-sm">
        This module will be implemented in upcoming development days.
      </p>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <MainLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="workspace" element={<WorkspacePage />} />
            <Route path="issues" element={<IssuesPage />} />
            <Route path="prd" element={<PRDWorkspacePage />} />
            <Route path="knowledge" element={<KnowledgePage />} />
            <Route path="ownership" element={<OwnershipPage />} />
            <Route
              path="settings"
              element={<PlaceholderModule title="Settings" />}
            />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
