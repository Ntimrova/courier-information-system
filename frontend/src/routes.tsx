/** Опис усіх маршрутів застосунку. */

import { Navigate, Route, Routes } from 'react-router-dom';

import { GuestRoute, ProtectedRoute, RoleRoute } from '@/auth/ProtectedRoute';
import { AppLayout } from '@/components/layout/AppLayout';
import { LoginPage } from '@/features/auth/LoginPage';
import { RegisterPage } from '@/features/auth/RegisterPage';
import { DashboardPage } from '@/features/dashboard/DashboardPage';
import { MapPage } from '@/features/map/MapPage';
import { OrderCreatePage } from '@/features/orders/OrderCreatePage';
import { OrderDetailPage } from '@/features/orders/OrderDetailPage';
import { OrderEditPage } from '@/features/orders/OrderEditPage';
import { OrdersListPage } from '@/features/orders/OrdersListPage';
import { ProfilePage } from '@/features/profile/ProfilePage';
import { RouteMapPage } from '@/features/route/RouteMapPage';
import { TrackingPage } from '@/features/tracking/TrackingPage';
import { UserCreatePage } from '@/features/users/UserCreatePage';
import { UserEditPage } from '@/features/users/UserEditPage';
import { UsersListPage } from '@/features/users/UsersListPage';
import { ForbiddenPage } from '@/pages/ForbiddenPage';
import { NotFoundPage } from '@/pages/NotFoundPage';

export function AppRoutes() {
  return (
    <Routes>
      {/* Публічна сторінка відстеження - доступна без входу, будь-кому */}
      <Route path="/tracking" element={<TrackingPage />} />

      {/* Сторінки для неавторизованих */}
      <Route element={<GuestRoute />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route>

      {/* Усе інше вимагає входу */}
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/profile" element={<ProfilePage />} />

          {/* Замовлення: ADMIN/DISPATCHER - усі, CUSTOMER - власні, COURIER - призначені */}
          <Route
            element={<RoleRoute allow={['ADMIN', 'DISPATCHER', 'CUSTOMER', 'COURIER']} />}
          >
            <Route path="/orders" element={<OrdersListPage />} />
            <Route path="/orders/:id" element={<OrderDetailPage />} />
          </Route>
          <Route element={<RoleRoute allow={['ADMIN', 'DISPATCHER', 'CUSTOMER']} />}>
            <Route path="/orders/:id/edit" element={<OrderEditPage />} />
            <Route path="/orders/new" element={<OrderCreatePage />} />
          </Route>

          {/* Кур'єр: маршрут на сьогодні */}
          <Route element={<RoleRoute allow={['COURIER']} />}>
            <Route path="/route" element={<RouteMapPage />} />
          </Route>

          {/* Диспетчер/адмін: карта активних доставок */}
          <Route element={<RoleRoute allow={['ADMIN', 'DISPATCHER']} />}>
            <Route path="/map" element={<MapPage />} />
          </Route>

          {/* Користувачі: перегляд і зміни - лише ADMIN */}
          <Route element={<RoleRoute allow={['ADMIN']} />}>
            <Route path="/users" element={<UsersListPage />} />
          </Route>
          <Route element={<RoleRoute allow={['ADMIN']} />}>
            <Route path="/users/new" element={<UserCreatePage />} />
            <Route path="/users/:id/edit" element={<UserEditPage />} />
          </Route>

          <Route path="/403" element={<ForbiddenPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Route>
    </Routes>
  );
}
