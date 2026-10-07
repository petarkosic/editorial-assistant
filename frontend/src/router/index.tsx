import { lazy, Suspense, type ReactNode } from 'react';
import { createBrowserRouter } from 'react-router';
import App from '../App';
import { AppShell } from '../components/AppShell/AppShell';
import { PageLoader } from '../components/PageLoader/PageLoader';
import { RunsLayout } from '../components/runs/RunsLayout/RunsLayout';

const LandingPage = lazy(() => import('../pages/LandingPage/LandingPage'));
const RunsIndexPage = lazy(() => import('../pages/RunsIndexPage/RunsIndexPage'));
const RunDetailPage = lazy(() => import('../pages/RunDetailPage/RunDetailPage'));
const NotFoundPage = lazy(() => import('../pages/NotFoundPage/NotFoundPage'));

const withSuspense = (node: ReactNode) => (
	<Suspense fallback={<PageLoader />}>{node}</Suspense>
);

const router = createBrowserRouter([
	{
		element: <App />,
		children: [
			{ path: '/', element: withSuspense(<LandingPage />) },
			{
				element: <AppShell />,
				children: [
					{
						path: 'runs',
						element: <RunsLayout />,
						children: [
							{ index: true, element: withSuspense(<RunsIndexPage />) },
							{ path: ':id', element: withSuspense(<RunDetailPage />) },
						],
					},
				],
			},
			{ path: '*', element: withSuspense(<NotFoundPage />) },
		],
	},
]);

export default router;
