package org.matsim.lodz;

import com.google.inject.Inject;
import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.population.Leg;
import org.matsim.contrib.pseudosimulation.mobsim.transitperformance.TransitEmulator;
import org.matsim.pt.routes.TransitPassengerRoute;
import org.matsim.pt.transitSchedule.api.Departure;
import org.matsim.pt.transitSchedule.api.TransitRoute;
import org.matsim.pt.transitSchedule.api.TransitRouteStop;
import org.matsim.pt.transitSchedule.api.TransitSchedule;
import org.matsim.vehicles.Vehicle;

import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * D30: PT legs in pseudo-simulation iterations (PSim, MATSim 2026.0 binds no TransitEmulator). The passenger boards the first scheduled
 * departure of the leg's line route that leaves the access stop at or after the earliest departure time and alights at the scheduled
 * arrival at the egress stop. This equals the QSim when PT vehicles keep to the timetable and are never full: in Lodz PT runs on its own
 * pseudo-network (one link between stops, no car interaction) and the vehicles have full capacity for a 10% sample.
 * ponytail: no crowding and no delays; record QSim stop-to-stop times if PT ever shares links with cars or gets full.
 */
public final class ScheduleTransitEmulator implements TransitEmulator {

	private record Line( double[] times, Departure[] departures, List<TransitRouteStop> stops ) {}

	private final Map<TransitRoute, Line> lines = new HashMap<>();
	private final TransitSchedule schedule;

	@Inject
	public ScheduleTransitEmulator( TransitSchedule schedule ) {
		this.schedule = schedule;
	}

	private Line line( TransitRoute route ) {
		synchronized ( lines ) {
			return lines.computeIfAbsent( route, r -> {
				Departure[] d = r.getDepartures().values().stream()
						.sorted( ( a, b ) -> Double.compare( a.getDepartureTime(), b.getDepartureTime() ) ).toArray( Departure[]::new );
				return new Line( Arrays.stream( d ).mapToDouble( Departure::getDepartureTime ).toArray(), d, r.getStops() );
			} );
		}
	}

	@Override
	public Trip findTrip( Leg leg, double earliestDepartureTime_s ) {
		if ( !( leg.getRoute() instanceof TransitPassengerRoute route ) ) return null;
		TransitRoute tr = schedule.getTransitLines().get( route.getLineId() ).getRoutes().get( route.getRouteId() );
		Line l = line( tr );
		int access = -1, egress = -1;
		for ( int i = 0; i < l.stops().size(); i++ ) {
			var id = l.stops().get( i ).getStopFacility().getId();
			if ( access < 0 && id.equals( route.getAccessStopId() ) ) access = i;
			else if ( access >= 0 && id.equals( route.getEgressStopId() ) ) { egress = i; break; }
		}
		if ( access < 0 || egress < 0 ) return null;
		double offAccess = l.stops().get( access ).getDepartureOffset().or( l.stops().get( access ).getArrivalOffset() ).seconds();
		double offEgress = l.stops().get( egress ).getArrivalOffset().or( l.stops().get( egress ).getDepartureOffset() ).seconds();
		int k = Arrays.binarySearch( l.times(), earliestDepartureTime_s - offAccess );
		if ( k < 0 ) k = -k - 1;
		if ( k >= l.times().length ) return null; // no later departure: PSim then counts the leg as instantaneous (QSim: stuck)
		Departure dep = l.departures()[k];
		Id<Vehicle> vehicle = dep.getVehicleId();
		return new Trip( vehicle, l.times()[k] + offAccess, l.times()[k] + offEgress );
	}
}
