package org.matsim.lodz;

import com.google.inject.Inject;
import com.google.inject.Provider;
import com.google.inject.Singleton;
import org.matsim.api.core.v01.Scenario;
import org.matsim.api.core.v01.TransportMode;
import org.matsim.api.core.v01.events.Event;
import org.matsim.contrib.pseudosimulation.MobSimSwitcher;
import org.matsim.contrib.pseudosimulation.PSimConfigGroup;
import org.matsim.contrib.pseudosimulation.mobsim.PSim;
import org.matsim.contrib.pseudosimulation.mobsim.transitperformance.TransitEmulator;
import org.matsim.contrib.pseudosimulation.replanning.PlanCatcher;
import org.matsim.api.core.v01.events.LinkEnterEvent;
import org.matsim.api.core.v01.events.LinkLeaveEvent;
import org.matsim.api.core.v01.events.VehicleEntersTrafficEvent;
import org.matsim.api.core.v01.events.VehicleLeavesTrafficEvent;
import org.matsim.api.core.v01.events.handler.LinkEnterEventHandler;
import org.matsim.api.core.v01.events.handler.LinkLeaveEventHandler;
import org.matsim.api.core.v01.events.handler.VehicleEntersTrafficEventHandler;
import org.matsim.api.core.v01.events.handler.VehicleLeavesTrafficEventHandler;
import org.matsim.api.core.v01.network.Network;
import org.matsim.core.api.experimental.events.VehicleArrivesAtFacilityEvent;
import org.matsim.core.api.experimental.events.handler.VehicleArrivesAtFacilityEventHandler;
import org.matsim.core.config.groups.TravelTimeCalculatorConfigGroup;
import org.matsim.core.trafficmonitoring.TravelTimeCalculator;
import org.matsim.core.api.experimental.events.EventsManager;
import org.matsim.core.config.Config;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.controler.AbstractModule;
import org.matsim.core.controler.Controler;
import org.matsim.core.events.handler.EventHandler;
import org.matsim.core.mobsim.framework.Mobsim;
import org.matsim.core.mobsim.qsim.QSimProvider;
import org.matsim.core.router.util.TravelTime;

/**
 * D30: pseudo-simulation (contrib pseudosimulation 2026.0) between QSim iterations, set up like RunPSim but inside our controler
 * (ride, taste variations, SimWrapper stay). Active only when the config has a psim module (e.g. --config:psim.iterationsPerCycle=10).
 * Differences to RunPSim 2026.0: (1) car routing (and ride, which uses the car times) takes the PSim travel times, which are not reset
 * in PSim iterations; RunPSim binds only the unnamed TravelTime, so the router would see the sparse PSim events of replanned agents only;
 * (2) PT legs from {@link ScheduleTransitEmulator}; (3) PSim threads send events through one lock, because the events manager is
 * single-threaded and unsynchronised (as RunPSim demands, events of PSim are not in time order).
 */
public final class PSimSetup {
	private PSimSetup() {}

	public static boolean active( Config config ) {
		return config.getModules().containsKey( PSimConfigGroup.GROUP_NAME );
	}

	public static void prepareConfig( Config config ) {
		ConfigUtils.addOrGetModule( config, PSimConfigGroup.class );
		config.eventsManager().setSynchronizeOnSimSteps( false );
		config.eventsManager().setNumberOfThreads( 1 );
	}

	public static void prepareControler( Controler controler ) {
		PSimConfigGroup psim = ConfigUtils.addOrGetModule( controler.getConfig(), PSimConfigGroup.class );
		// the trips writer cannot handle the partial plans of PSim iterations: write trips only in the last iteration (always QSim),
		// so output_trips.csv (mode shares in asc.py, SimWrapper) still comes from a full QSim iteration
		controler.getConfig().controller().setWriteTripsInterval( controler.getConfig().controller().getLastIteration() );
		MobSimSwitcher switcher = new MobSimSwitcher( psim, controler.getScenario() );
		controler.addOverridingModule( new AbstractModule() {
			@Override
			public void install() {
				bind( PlanCatcher.class ).in( Singleton.class );
				bind( MobSimSwitcher.class ).toInstance( switcher );
				addControllerListenerBinding().toInstance( switcher );
				bind( QSimTravelTimes.class ).in( Singleton.class );
				addEventHandlerBinding().to( QSimTravelTimes.class );
				bind( TravelTime.class ).toProvider( QSimTravelTimes.class );
				addTravelTimeBinding( TransportMode.car ).toProvider( QSimTravelTimes.class );
				bind( TransitEmulator.class ).to( ScheduleTransitEmulator.class ).in( Singleton.class );
				bind( QSimProvider.class );
				bindMobsim().toProvider( Switching.class );
			}
		} );
	}

	static final class Switching implements Provider<Mobsim> {
		@Inject private MobSimSwitcher switcher;
		@Inject private QSimProvider qsim;
		@Inject private Scenario scenario;
		@Inject private EventsManager events;
		@Inject private PlanCatcher plans;
		@Inject private QSimTravelTimes travelTimes;
		@Inject private TransitEmulator transit;

		@Override
		public Mobsim get() {
			return switcher.isQSimIteration() ? qsim.get()
					: new PSim( scenario, new Locked( events ), plans.getPlansForPSim(), travelTimes.get(), transit );
		}
	}

	/**
	 * Car link times from QSim iterations only. PSimTravelTimeCalculator (2026.0) skips only its own reset, while the events manager
	 * resets the inner calculator at every iteration start; PSim then drove cars on an almost empty network (local test, same persons:
	 * PSim / QSim car leg time 0.52). Here the inner calculator sees events and is reset only in QSim iterations.
	 */
	static final class QSimTravelTimes implements Provider<TravelTime>, LinkEnterEventHandler, LinkLeaveEventHandler,
			VehicleEntersTrafficEventHandler, VehicleLeavesTrafficEventHandler, VehicleArrivesAtFacilityEventHandler {
		private final TravelTimeCalculator calc;
		private final MobSimSwitcher switcher;
		private boolean resetPending = false;

		@Inject QSimTravelTimes( Network network, TravelTimeCalculatorConfigGroup ttc, MobSimSwitcher switcher ) {
			this.calc = new TravelTimeCalculator( network, ttc );
			this.switcher = switcher;
		}

		@Override public TravelTime get() { return calc.getLinkTravelTimes(); }
		@Override public void reset( int iteration ) { resetPending = true; } // applied with the first QSim event: PSim iterations keep the data

		private boolean take() {
			if ( !switcher.isQSimIteration() ) return false;
			if ( resetPending ) { calc.reset( 0 ); resetPending = false; }
			return true;
		}

		@Override public void handleEvent( LinkEnterEvent e ) { if ( take() ) calc.handleEvent( e ); }
		@Override public void handleEvent( LinkLeaveEvent e ) { if ( take() ) calc.handleEvent( e ); }
		@Override public void handleEvent( VehicleEntersTrafficEvent e ) { if ( take() ) calc.handleEvent( e ); }
		@Override public void handleEvent( VehicleLeavesTrafficEvent e ) { if ( take() ) calc.handleEvent( e ); }
		@Override public void handleEvent( VehicleArrivesAtFacilityEvent e ) { if ( take() ) calc.handleEvent( e ); }
	}

	/** Serialises processEvent of the PSim threads; everything else goes straight to the controler's events manager. */
	record Locked( EventsManager d ) implements EventsManager {
		@Override public void processEvent( Event event ) { synchronized ( d ) { d.processEvent( event ); } }
		@Override public void addHandler( EventHandler handler ) { d.addHandler( handler ); }
		@Override public void removeHandler( EventHandler handler ) { d.removeHandler( handler ); }
		@Override public void resetHandlers( int iteration ) { d.resetHandlers( iteration ); }
		@Override public void initProcessing() { d.initProcessing(); }
		@Override public void afterSimStep( double time ) { d.afterSimStep( time ); }
		@Override public void finishProcessing() { d.finishProcessing(); }
	}
}
