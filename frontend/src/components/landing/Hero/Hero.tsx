import { Icon } from '../../ui';
import { Container } from '../Container/Container';
import { HeroPeek } from '../HeroPeek/HeroPeek';
import { LinkButton } from '../../LinkButton/LinkButton';
import { Eyebrow } from '../SectionHeading/SectionHeading';
import styles from './Hero.module.css';

export function Hero() {
	return (
		<Container as='section' className={styles.hero}>
			<div>
				<Eyebrow>AI newsroom, human in charge</Eyebrow>
				<h1 className={styles.title}>
					From headline to draft, with an editor at every gate.
				</h1>
				<p className={styles.lead}>
					Scout the news, research the stories you pick, and write a sourced
					draft. Nothing moves forward until you approve it.
				</p>
				<div className={styles.actions}>
					<LinkButton to='/runs'>
						Start a run <Icon name='arrowRight' strokeWidth={2.4} />
					</LinkButton>
					<LinkButton href='#how' variant='secondary'>
						See how it works
					</LinkButton>
				</div>
			</div>

			<HeroPeek />
		</Container>
	);
}
