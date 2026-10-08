import { Fragment, useState, type ReactNode } from 'react';
import type { ToolCallTraceEntry } from '../../../api/runs';
import { RESEARCHING_MESSAGES } from '../../../lib/progressMessages';
import { Badge, ElapsedTime, ProgressLine } from '../../ui';
import { describeStep } from './describeStep';
import styles from './ResearchTrail.module.css';

interface ResearchTrailProps {
	toolCalls: ToolCallTraceEntry[];
	/** The agent is still working: show only the cycling progress captions. */
	live?: boolean;
	/** Research time in seconds: counting up while live, the final figure otherwise. */
	seconds?: number | null;
	/** When `seconds` was fetched, so the live timer can keep ticking between polls. */
	since?: number;
}

function Icon({ children }: { children: ReactNode }) {
	return (
		<svg
			width='14'
			height='14'
			viewBox='0 0 24 24'
			fill='none'
			stroke='currentColor'
			strokeWidth='2.2'
			strokeLinecap='round'
			strokeLinejoin='round'
			aria-hidden='true'
		>
			{children}
		</svg>
	);
}

const SearchIcon = () => (
	<Icon>
		<circle cx='11' cy='11' r='7' />
		<path d='M21 21l-4.3-4.3' />
	</Icon>
);

const PageIcon = () => (
	<Icon>
		<path d='M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z' />
		<path d='M14 3v5h5' />
	</Icon>
);

const CheckIcon = () => (
	<Icon>
		<path d='M5 12.5l4.5 4.5L19 7.5' />
	</Icon>
);

function TrailStep({
	entry,
	finishLabel,
}: {
	entry: ToolCallTraceEntry;
	finishLabel: string;
}) {
	const view = describeStep(entry);

	if (view.kind === 'search') {
		return (
			<li className={styles.step}>
				<span className={styles.icon}>
					<SearchIcon />
				</span>
				<div className={styles.body}>
					<span className={styles.label}>Searched</span>
					<span className={styles.main}>
						{view.invalid ? 'Invalid search (no query)' : view.query}
					</span>
					{view.resultCount !== null ? (
						<span className={styles.meta}>
							{view.resultCount} {view.resultCount === 1 ? 'result' : 'results'}
						</span>
					) : null}
				</div>
			</li>
		);
	}

	if (view.kind === 'read') {
		return (
			<li className={styles.step}>
				<span className={styles.icon}>
					<PageIcon />
				</span>
				<div className={styles.body}>
					<span className={styles.label}>
						{view.status === 'ok' ? 'Read' : 'Couldn’t read'}
					</span>
					<a
						className={styles.main}
						href={view.url}
						target='_blank'
						rel='noreferrer'
						title={view.url}
					>
						{view.host}
					</a>
					<span className={styles.meta}>
						{view.status ? (
							<Badge tone={view.status === 'ok' ? 'success' : 'warning'}>
								{view.status}
							</Badge>
						) : null}
						{view.chars ? `${view.chars.toLocaleString()} chars` : null}
					</span>
				</div>
			</li>
		);
	}

	if (view.kind === 'finish') {
		return (
			<li className={styles.step}>
				<span className={styles.icon}>
					<CheckIcon />
				</span>
				<div className={styles.body}>
					<span className={styles.main}>{finishLabel}</span>
					{view.forced ? (
						<span className={styles.meta}>stopped at the tool-call limit</span>
					) : null}
				</div>
			</li>
		);
	}

	return (
		<li className={styles.step}>
			<span className={styles.icon}>
				<SearchIcon />
			</span>
			<div className={styles.body}>
				<span className={styles.label}>{view.label}</span>
				<span className={styles.meta}>{view.detail}</span>
			</div>
		</li>
	);
}

export function ResearchTrail({
	toolCalls,
	live = false,
	seconds,
	since,
}: ResearchTrailProps) {
	const [open, setOpen] = useState(false);

	if (!live && toolCalls.length === 0) return null;

	if (live) {
		return (
			<ProgressLine
				messages={RESEARCHING_MESSAGES}
				trailing={<ElapsedTime seconds={seconds} running since={since} />}
			/>
		);
	}

	const firstFinish = toolCalls.findIndex((e) => e.tool === 'finish_research');
	const hasFollowUp = firstFinish !== -1 && firstFinish < toolCalls.length - 1;

	const list = (
		<ol className={styles.list}>
			{toolCalls.map((entry, i) => (
				<Fragment key={i}>
					{hasFollowUp && i === firstFinish + 1 ? (
						<li className={styles.phase}>Follow-up on open questions</li>
					) : null}
					<TrailStep
						entry={entry}
						finishLabel={
							!hasFollowUp
								? 'Submitted the brief'
								: i === firstFinish
									? 'Initial brief submitted'
									: 'Final brief submitted'
						}
					/>
				</Fragment>
			))}
		</ol>
	);

	return (
		<section>
			<button
				type='button'
				className={styles.toggle}
				aria-expanded={open}
				onClick={() => setOpen((v) => !v)}
			>
				<span>Research trail</span>
				<Badge tone='neutral'>
					{toolCalls.length} {toolCalls.length === 1 ? 'step' : 'steps'}
				</Badge>
				<ElapsedTime seconds={seconds} prefix='·' />
				<svg
					className={styles.chevron}
					data-open={open}
					width='14'
					height='14'
					viewBox='0 0 24 24'
					fill='none'
					stroke='currentColor'
					strokeWidth='2.5'
					strokeLinecap='round'
					strokeLinejoin='round'
					aria-hidden='true'
				>
					<path d='M6 9l6 6 6-6' />
				</svg>
			</button>
			{open ? <div className={styles.reveal}>{list}</div> : null}
		</section>
	);
}
