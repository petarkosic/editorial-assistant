import { Icon } from '../Icon/Icon';
import styles from './Stepper.module.css';

export interface StepperStep {
	id: string;
	label: string;
}

export interface StepperProps {
	steps: StepperStep[];
	currentStepId: string;
	/** 'success': every step is done. 'danger': the current step failed or was rejected. */
	outcome?: 'success' | 'danger';
	/** When set, each step becomes a button that reports the id it was clicked on. */
	onStepClick?: (stepId: string) => void;
}

export function Stepper({
	steps,
	currentStepId,
	outcome,
	onStepClick,
}: StepperProps) {
	const currentIndex = steps.findIndex((s) => s.id === currentStepId);
	return (
		<ol className={styles.list}>
			{steps.map((step, index) => {
				const isCurrent = step.id === currentStepId;
				const isComplete =
					outcome === 'success' || (currentIndex >= 0 && index < currentIndex);
				const isFailed = outcome === 'danger' && isCurrent;
				const content = (
					<>
						<span className={styles.dot} aria-hidden='true'>
							{isComplete ? (
								<Icon name='check' size={12} strokeWidth={3} />
							) : isFailed ? (
								<Icon name='close' size={12} strokeWidth={3} />
							) : (
								index + 1
							)}
						</span>
						{step.label}
					</>
				);
				return (
					<li
						key={step.id}
						className={styles.step}
						aria-current={isCurrent ? 'step' : undefined}
						data-complete={isComplete ? 'true' : undefined}
						data-outcome={
							outcome === 'success'
								? 'success'
								: isFailed
									? 'danger'
									: undefined
						}
					>
						{onStepClick ? (
							<button
								type='button'
								className={styles.stepButton}
								onClick={() => onStepClick(step.id)}
							>
								{content}
							</button>
						) : (
							content
						)}
					</li>
				);
			})}
		</ol>
	);
}
