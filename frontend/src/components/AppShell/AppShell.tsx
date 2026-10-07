import { Outlet } from 'react-router';
import styles from './AppShell.module.css';

export function AppShell() {
	return (
		<div className={styles.shell}>
			<Outlet />
		</div>
	);
}
