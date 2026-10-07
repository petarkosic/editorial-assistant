import styles from './PageLoader.module.css';

export function PageLoader() {
	return (
		<p role='status' className={styles.loader}>
			Loading…
		</p>
	);
}
