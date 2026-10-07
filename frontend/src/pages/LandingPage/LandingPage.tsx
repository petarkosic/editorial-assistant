import { CallToAction } from '../../components/landing/CallToAction/CallToAction';
import { Features } from '../../components/landing/Features/Features';
import { Hero } from '../../components/landing/Hero/Hero';
import { HowItWorks } from '../../components/landing/HowItWorks/HowItWorks';
import { LandingFooter } from '../../components/landing/LandingFooter/LandingFooter';
import { LandingNav } from '../../components/landing/LandingNav/LandingNav';

export default function LandingPage() {
	return (
		<>
			<LandingNav />
			<Hero />
			<HowItWorks />
			<Features />
			<CallToAction />
			<LandingFooter />
		</>
	);
}
