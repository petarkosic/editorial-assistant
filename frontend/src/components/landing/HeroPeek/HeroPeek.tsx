import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { Stepper } from '../../ui';
import { STAGE_MS, STAGES } from '../content';
import { PeekStages } from './PeekStages';
import styles from './HeroPeek.module.css';

export function HeroPeek() {
	const [stage, setStage] = useState(0);
	const [paused, setPaused] = useState(false);
	// Bumped on a manual stage click so the bar restarts even on the same stage.
	const [cycle, setCycle] = useState(0);
	// Time left in the current stage, so a hover pause resumes where it stopped.
	const remaining = useRef(STAGE_MS);
	const startedAt = useRef(0);

	// Declared before the timer effect: on a stage change the timer's cleanup runs
	// first, then this resets the budget, then the timer starts with a full stage.
	useEffect(() => {
		remaining.current = STAGE_MS;
	}, [stage, cycle]);

	useEffect(() => {
		const reduced = window.matchMedia(
			'(prefers-reduced-motion: reduce)',
		).matches;
		if (paused || reduced) return;

		startedAt.current = Date.now();
		const id = window.setTimeout(
			() => setStage((s) => (s + 1) % STAGES.length),
			remaining.current,
		);

		return () => {
			window.clearTimeout(id);
			remaining.current = Math.max(
				0,
				remaining.current - (Date.now() - startedAt.current),
			);
		};
	}, [stage, paused, cycle]);

	return (
		<div className={styles.root}>
			<div
				className={styles.progress}
				data-paused={paused}
				style={{ '--stage-ms': `${STAGE_MS}ms` } as CSSProperties}
				aria-hidden='true'
			>
				{STAGES.map((s, i) => {
					const state = i < stage ? 'done' : i === stage ? 'active' : 'todo';
					return (
						<span key={s.id} className={styles.segment}>
							<span
								key={`${state}-${cycle}`}
								className={styles.fill}
								data-state={state}
							/>
						</span>
					);
				})}
			</div>
			<p className={styles.hint}>
				{paused ? 'Paused' : 'Auto-playing'} · click a stage to jump to it
			</p>

			<div
				className={styles.card}
				onMouseEnter={() => setPaused(true)}
				onMouseLeave={() => setPaused(false)}
			>
				<Stepper
					steps={STAGES}
					currentStepId={STAGES[stage].id}
					onStepClick={(id) => {
						setStage(STAGES.findIndex((s) => s.id === id));
						setCycle((c) => c + 1);
					}}
				/>

				<PeekStages stage={stage} />
			</div>
		</div>
	);
}
