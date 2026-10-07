import { Outlet } from 'react-router';
import { Providers } from './components/Providers/Providers';
import { ToastProvider } from './components/ui';

export default function App() {
	return (
		<Providers>
			<ToastProvider>
				<Outlet />
			</ToastProvider>
		</Providers>
	);
}
