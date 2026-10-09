import { useOutletContext } from 'react-router';
import { Button, Icon } from '../../ui';
import styles from './RunsIndex.module.css';

interface RunsLayoutContext {
	openNewRun: () => void;
	hasRuns: boolean;
}

export function RunsIndex() {
	const { openNewRun, hasRuns } = useOutletContext<RunsLayoutContext>();

	return (
		<div className={styles.wrap}>
			<div className={styles.icon} aria-hidden='true'>
				<Icon name='book' size={28} strokeWidth={1.6} />
			</div>
			{hasRuns ? (
				<>
					<h1>No run selected</h1>
					<p>
						Pick a run from the list, or start a new one with &ldquo;New
						run&rdquo;.
					</p>
				</>
			) : (
				<>
					<h1>No runs yet</h1>
					<p>
						Start a run to have the scout find today&rsquo;s important stories.
					</p>
					<Button onClick={openNewRun} className={styles.cta}>
						New run
					</Button>
				</>
			)}
		</div>
	);
}
