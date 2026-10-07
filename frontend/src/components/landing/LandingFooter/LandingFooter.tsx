import { Link } from 'react-router';
import { BrandLink } from '../../BrandLink/BrandLink';
import { Container } from '../Container/Container';
import styles from './LandingFooter.module.css';

export function LandingFooter() {
	return (
		<footer className={styles.footer}>
			<Container className={styles.top}>
				<div className={styles.brand}>
					<BrandLink />
					<p>
						Scout the news, research the story, draft the article. You decide
						what ships.
					</p>
				</div>
				<div className={styles.column}>
					<h4>Product</h4>
					<a href='#how'>How it works</a>
					<a href='#features'>Features</a>
					<Link to='/runs'>Open app</Link>
				</div>
			</Container>
			<Container className={styles.bottom}>
				<span>&copy; {new Date().getFullYear()} Editorial Assistant</span>
			</Container>
		</footer>
	);
}
