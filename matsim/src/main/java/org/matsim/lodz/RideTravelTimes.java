package org.matsim.lodz;

import com.google.inject.Inject;
import com.google.inject.name.Named;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.Scenario;
import org.matsim.api.core.v01.TransportMode;
import org.matsim.api.core.v01.network.Link;
import org.matsim.api.core.v01.population.Leg;
import org.matsim.api.core.v01.population.Person;
import org.matsim.api.core.v01.population.PlanElement;
import org.matsim.core.controler.events.ReplanningEvent;
import org.matsim.core.controler.listener.ReplanningListener;
import org.matsim.core.population.routes.NetworkRoute;
import org.matsim.core.router.util.TravelTime;
import org.matsim.core.utils.timing.TimeInterpretation;
import org.matsim.core.utils.timing.TimeTracker;

/**
 * The qsim moves ride passengers by the travel time stored in the route, which is set only when the route is computed. Plans routed in
 * the empty network of iteration 0 would keep free-flow times (and a too good score) for the whole run. After replanning (core listeners run
 * first; before the mobsim the travel times are already reset) the time of each selected ride leg is therefore recomputed along its route
 * with the car travel times of the previous iteration.
 */
public final class RideTravelTimes implements ReplanningListener {
	private static final Logger LOG = LogManager.getLogger( RideTravelTimes.class );
	@Inject private Scenario scenario;
	@Inject private TimeInterpretation timeInterpretation;
	@Inject @Named(TransportMode.car) private TravelTime travelTime;

	@Override
	public void notifyReplanning( ReplanningEvent event ) {
		double before = 0, after = 0;
		int legs = 0;
		var links = scenario.getNetwork().getLinks();
		for ( Person person : scenario.getPopulation().getPersons().values() ) {
			TimeTracker time = new TimeTracker( timeInterpretation );
			for ( PlanElement element : person.getSelectedPlan().getPlanElements() ) {
				if ( element instanceof Leg leg && TransportMode.ride.equals( leg.getMode() ) && leg.getRoute() instanceof NetworkRoute route
						&& !route.getStartLinkId().equals( route.getEndLinkId() ) ) {
					double start = time.getTime().seconds(), now = start;
					for ( Id<Link> id : route.getLinkIds() ) {
						now += travelTime.getLinkTravelTime( links.get( id ), now, null, null );
					}
					now += travelTime.getLinkTravelTime( links.get( route.getEndLinkId() ), now, null, null ); // a car also drives its last link
					before += route.getTravelTime().orElse( 0 );
					after += now - start;
					legs++;
					route.setTravelTime( now - start );
					leg.setTravelTime( now - start );
				}
				time.addElement( element );
			}
		}
		LOG.info( "ride legs {}, mean travel time [s] before {}, after {}", legs, Math.round( before / Math.max( legs, 1 ) ), Math.round( after / Math.max( legs, 1 ) ) );
	}
}
