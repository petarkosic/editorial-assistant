import { BrandLink } from '../BrandLink/BrandLink';
import { LinkButton } from '../LinkButton/LinkButton';
import styles from './NotFound.module.css';

interface NotFoundProps {
	/** Render inside an existing layout (no header, no full-height page). */
	compact?: boolean;
}

export function NotFound({ compact = false }: NotFoundProps) {
	return (
		<div className={styles.page} data-compact={compact}>
			{compact ? null : (
				<header className={styles.header}>
					<BrandLink />
				</header>
			)}

			<main className={styles.main}>
				<p className={styles.code} aria-hidden='true'>
					404
				</p>
				<h1 className={styles.title}>
					{compact ? 'Run not found' : 'Page not found'}
				</h1>
				<p className={styles.text}>
					{compact
						? "This run doesn't exist, or it was deleted. Pick another one from the list or start a new run."
						: "The page you're looking for doesn't exist or has moved. Head back to the start, or jump straight into your runs."}
				</p>
				<div className={styles.actions}>
					{compact ? (
						<LinkButton to='/runs'>Back to runs</LinkButton>
					) : (
						<>
							<LinkButton to='/'>Back to home</LinkButton>
							<LinkButton to='/runs' variant='secondary'>
								Open app
							</LinkButton>
						</>
					)}
				</div>
			</main>
		</div>
	);
}
