import { Badge, Button } from '../../ui';
import type { Feature } from '../content';
import { FlagNote } from '../FlagNote/FlagNote';
import styles from './visuals.module.css';

const SCORES: [label: string, percent: number][] = [
	['Accuracy', 90],
	['Clarity', 100],
	['Sourcing', 76],
];

/** The mini app snippet at the top of each feature card. */
export function FeatureVisual({ id }: { id: Feature['id'] }) {
	switch (id) {
		case 'gates':
			return (
				<div className={styles.panel}>
					<h4>Research brief</h4>
					<div className={styles.row}>
						<Badge tone='warning'>awaiting you</Badge>
					</div>
					<div className={styles.buttons}>
						<Button size='sm' tabIndex={-1}>
							Write draft
						</Button>
						<Button size='sm' variant='secondary' tabIndex={-1}>
							Reject
						</Button>
					</div>
				</div>
			);
		case 'scores':
			return (
				<div className={styles.panel}>
					<div className={styles.row}>
						<Badge tone='success'>4.4/5</Badge>
						<span className={styles.muted}>Draft quality</span>
					</div>
					{SCORES.map(([label, percent]) => (
						<div key={label} className={styles.score}>
							<span>{label}</span>
							<span className={styles.track}>
								<span style={{ width: `${percent}%` }} />
							</span>
						</div>
					))}
				</div>
			);
		case 'sources':
			return (
				<ul className={styles.list}>
					<li>
						<span>reuters.com</span>
						<Badge tone='success'>ok</Badge>
					</li>
					<li>
						<span>faa.gov</span>
						<Badge tone='success'>ok</Badge>
					</li>
					<li>
						<span>paywalled-news.com</span>
						<Badge tone='warning'>failed</Badge>
					</li>
				</ul>
			);
		case 'flags':
			return (
				<div className={styles.panel}>
					<h4>Fact-check flags</h4>
					<FlagNote size='sm'>Two outlets report different counts</FlagNote>
					<h4 className={styles.gap}>Open questions</h4>
					<p className={styles.muted}>Was the audit independent?</p>
				</div>
			);
		case 'edit':
			return (
				<div className={styles.panel}>
					<div className={styles.row}>
						<h4>Headline</h4>
						<Badge tone='info'>Edited</Badge>
					</div>
					<div className={styles.field}>
						Airline grounds 14 aircraft over maintenance-log gaps
					</div>
					<div className={styles.buttons}>
						<Button size='sm' tabIndex={-1}>
							Save
						</Button>
						<Button size='sm' variant='secondary' tabIndex={-1}>
							Cancel
						</Button>
					</div>
				</div>
			);
		case 'background':
			return (
				<ul className={styles.list}>
					<li>
						<span>Fleet grounded after audit</span>
						<Badge tone='info'>researching</Badge>
					</li>
					<li>
						<span>Central bank holds rates</span>
						<Badge tone='info'>synthesizing</Badge>
					</li>
					<li>
						<span>Council approves budget</span>
						<Badge tone='success'>draft ready</Badge>
					</li>
				</ul>
			);
	}
}
