import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import AppLayout from "./layouts/AppLayout";
const Admin = lazy(() => import("./pages/Admin"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Donations = lazy(() => import("./pages/Donations"));
const Login = lazy(() => import("./pages/Login"));
const Profile = lazy(() => import("./pages/Profile"));
const Register = lazy(() => import("./pages/Register"));
const DonationForm = lazy(() => import("./pages/DonationForm"));
const DonationDetail = lazy(() => import("./pages/DonationDetail"));
const Requests = lazy(() => import("./pages/Requests"));
const Matching = lazy(() => import("./pages/Matching"));
const Notifications = lazy(() => import("./pages/Notifications"));

export default function App() {
  return <Suspense fallback={<div className="grid min-h-screen place-items-center text-sm text-slate-500">Loading FoodLoop…</div>}><Routes>
    <Route path="/login" element={<Login />} />
    <Route path="/register" element={<Register />} />
    <Route element={<ProtectedRoute />}><Route element={<AppLayout />}>
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/donations" element={<Donations />} />
      <Route path="/donations/:donationId" element={<DonationDetail />} />
      <Route element={<ProtectedRoute roles={["donor"]} />}>
        <Route path="/donations/new" element={<DonationForm />} />
        <Route path="/donations/:donationId/edit" element={<DonationForm />} />
      </Route>
      <Route path="/requests" element={<Requests />} />
      <Route path="/matching" element={<Matching />} />
      <Route path="/notifications" element={<Notifications />} />
      <Route path="/profile" element={<Profile />} />
      <Route element={<ProtectedRoute roles={["admin"]} />}><Route path="/admin" element={<Admin />} /></Route>
    </Route></Route>
    <Route path="*" element={<Navigate to="/dashboard" replace />} />
  </Routes></Suspense>;
}
