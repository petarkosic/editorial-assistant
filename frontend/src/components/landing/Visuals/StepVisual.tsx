import { Badge } from '../../ui';
import type { Step } from '../content';
import { FlagNote } from '../FlagNote/FlagNote';
import { SourceChips } from '../SourceChips/SourceChips';
import styles from './visuals.module.css';

/** The mini app snippet at the top of each "How it works" card. */
export function StepVisual({ id }: { id: Step['id'] }) {
	switch (id) {
		case 'scout':
			return (
				<ul className={styles.list}>
					<li>
						<input type='checkbox' checked readOnly tabIndex={-1} />
						<span>Fleet grounded after audit</span>
						<Badge tone='info'>9.1</Badge>
					</li>
					<li>
						<input type='checkbox' checked readOnly tabIndex={-1} />
						<span>Central bank holds rates</span>
						<Badge tone='info'>8.4</Badge>
					</li>
					<li>
						<input type='checkbox' readOnly tabIndex={-1} />
						<span>Council approves budget</span>
						<Badge tone='info'>6.2</Badge>
					</li>
				</ul>
			);
		case 'research':
			return (
				<div className={styles.panel}>
					<h4>Key facts</h4>
					<ul>
						<li>14 of 52 aircraft grounded</li>
						<li>6-day return to service</li>
					</ul>
					<FlagNote size='sm' className={styles.pushDown}>
						Two outlets differ on counts
					</FlagNote>
				</div>
			);
		case 'synthesis':
			return (
				<div className={`${styles.panel} ${styles.draft}`}>
					<span style={{ width: '100%' }} />
					<span style={{ width: '92%' }} />
					<span style={{ width: '64%' }} />
					<div className={styles.draftFoot}>
						<SourceChips sources={['Reuters', 'FAA']} />
						<Badge tone='success'>4.4/5</Badge>
					</div>
				</div>
			);
	}
}
