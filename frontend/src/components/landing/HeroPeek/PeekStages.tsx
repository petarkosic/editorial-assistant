import { Badge, Button } from '../../ui';
import { FlagNote } from '../FlagNote/FlagNote';
import { SourceChips } from '../SourceChips/SourceChips';
import styles from './HeroPeek.module.css';

export function PeekStages({ stage }: { stage: number }) {
	return (
		<div className={styles.stages} aria-hidden='true'>
			<div className={styles.stage} data-active={stage === 0}>
				<p className={styles.meta}>Analysed 5 articles · 3 stories found</p>
				<div className={styles.bar}>
					<span className={styles.count}>
						<strong>2</strong> selected
					</span>
					<Button size='sm' tabIndex={-1}>
						Research 2 selected
					</Button>
				</div>
				<ul className={styles.stories}>
					<li>
						<input type='checkbox' checked readOnly tabIndex={-1} />
						<span>
							Regional carrier grounds fleet after inspection failures
						</span>
						<Badge tone='neutral'>pending</Badge>
					</li>
					<li>
						<input type='checkbox' checked readOnly tabIndex={-1} />
						<span>Central bank holds rates, signals cuts later this year</span>
						<Badge tone='neutral'>pending</Badge>
					</li>
					<li>
						<input type='checkbox' readOnly tabIndex={-1} />
						<span>Local council approves new transit budget</span>
						<Badge tone='neutral'>pending</Badge>
					</li>
				</ul>
			</div>

			<div className={styles.stage} data-active={stage === 1}>
				<h3 className={styles.title}>
					Regional carrier grounds fleet after inspection failures
				</h3>
				<p className={styles.summary}>
					A mid-sized airline grounded 14 aircraft after an audit found
					maintenance-log discrepancies.
				</p>
				<h4 className={styles.label}>Key facts</h4>
				<ul className={styles.facts}>
					<li>14 of 52 aircraft grounded pending re-inspection</li>
					<li>Carrier estimates a 6-day return to full service</li>
				</ul>
				<h4 className={styles.label}>Fact-check flags</h4>
				<FlagNote>Two outlets report different aircraft counts.</FlagNote>
				<div className={styles.actions}>
					<Button tabIndex={-1}>Write draft</Button>
				</div>
			</div>

			<div className={styles.stage} data-active={stage === 2}>
				<h4 className={styles.label}>Draft</h4>
				<h3 className={styles.title}>
					Regional airline grounds 14 aircraft over maintenance-log gaps
				</h3>
				<p className={styles.summary}>
					The carrier expects to restore full service within six days, pending
					re-inspection.
				</p>
				<h4 className={styles.label}>Sources</h4>
				<SourceChips
					sources={['Reuters', 'FAA', 'Aviation Herald']}
					className={styles.chipsRow}
				/>
				<div className={styles.scoreRow}>
					<Badge tone='success'>4.4/5</Badge>
					<span>Draft quality</span>
				</div>
				<div className={styles.actions}>
					<Button tabIndex={-1}>Approve</Button>
					<Button variant='secondary' tabIndex={-1}>
						Reject
					</Button>
				</div>
			</div>
		</div>
	);
}
