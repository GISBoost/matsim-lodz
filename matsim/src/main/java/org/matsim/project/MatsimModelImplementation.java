/* *********************************************************************** *
 * project: org.matsim.*												   *
 *                                                                         *
 * *********************************************************************** *
 *                                                                         *
 * copyright       : (C) 2008 by the members listed in the COPYING,        *
 *                   LICENSE and WARRANTY file.                            *
 * email           : info at matsim dot org                                *
 *                                                                         *
 * *********************************************************************** *
 *                                                                         *
 *   This program is free software; you can redistribute it and/or modify  *
 *   it under the terms of the GNU General Public License as published by  *
 *   the Free Software Foundation; either version 2 of the License, or     *
 *   (at your option) any later version.                                   *
 *   See also COPYING, LICENSE and WARRANTY file                           *
 *                                                                         *
 * *********************************************************************** */
package org.matsim.project;

import org.apache.logging.log4j.core.tools.picocli.CommandLine;
import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.Scenario;
import org.matsim.api.core.v01.TransportMode;
import org.matsim.application.MATSimApplication;
import org.matsim.core.config.Config;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.config.groups.TasteVariationsConfigParameterSet;
import org.matsim.core.population.PersonUtils;
import org.matsim.core.population.PopulationUtils;
import org.matsim.core.controler.AbstractModule;
import org.matsim.core.controler.Controler;
import org.matsim.core.controler.OutputDirectoryHierarchy.OverwriteFileSetting;
import org.matsim.simwrapper.SimWrapperModule;
import com.google.inject.Inject;
import org.matsim.api.core.v01.network.Link;
import org.matsim.api.core.v01.population.Person;
import org.matsim.contrib.cadyts.car.CadytsCarModule;
import org.matsim.contrib.cadyts.car.CadytsContext;
import org.matsim.contrib.cadyts.general.CadytsConfigGroup;
import org.matsim.contrib.cadyts.general.CadytsScoring;
import org.matsim.core.scoring.ScoringFunction;
import org.matsim.core.scoring.ScoringFunctionFactory;
import org.matsim.core.scoring.SumScoringFunction;
import org.matsim.core.scoring.functions.CharyparNagelActivityScoring;
import org.matsim.core.scoring.functions.CharyparNagelAgentStuckScoring;
import org.matsim.core.scoring.functions.CharyparNagelLegScoring;
import org.matsim.core.scoring.functions.CharyparNagelMoneyScoring;
import org.matsim.core.scoring.functions.ModeUtilityParameters;
import org.matsim.core.scoring.functions.ScoringParameters;
import org.matsim.core.scoring.functions.ScoringParametersForPerson;
import org.matsim.vehicles.Vehicle;
import org.matsim.vehicles.VehicleType;
import org.matsim.vehicles.VehicleUtils;
import org.matsim.vehicles.Vehicles;

/**
 * @author nagel
 *
 */
@CommandLine.Command( header = ":: MyScenario ::", version = "1.0")
public class MatsimModelImplementation extends MATSimApplication {

	public MatsimModelImplementation() {
		super();
	}

	public static void main(String[] args) {
		MATSimApplication.execute(MatsimModelImplementation.class, "--config", "scenarios/equil/config-2026.xml");
	}

	@Override
	protected Config prepareConfig(Config config) {

		config.controller().setOverwriteFileSetting( OverwriteFileSetting.deleteDirectoryIfExists );

		// L8 M3: a cadytsCar module read from the config XML is a generic group; replace it by the typed one (params are kept)
		if ( config.getModules().containsKey( CadytsConfigGroup.GROUP_NAME ) ) {
			ConfigUtils.addOrGetModule( config, CadytsConfigGroup.class );
			// MATSim 2026.0 demands counts.countsScaleFactor == flowCapacityFactor, but Cadyts (SimResultsContainerImpl) and
			// CountsComparisonAlgorithm multiply simulated volumes by countsScaleFactor, so full-scale counts need 1/sample.
			// Relax the check for Cadyts runs only (storage == flow is still equal, so that check keeps its meaning).
			config.global().setRelativeToleranceForSampleSizeFactors( 1.0 );
		}

		// D30: pseudo-simulation between QSim iterations, only with a psim module (--config:psim.iterationsPerCycle=...)
		if ( org.matsim.lodz.PSimSetup.active( config ) ) org.matsim.lodz.PSimSetup.prepareConfig( config );

		// personal tastes (D20): module modeTaste holds the standard deviation of the mode constant per mode
		if ( config.getModules().containsKey( MODE_TASTE ) ) {
			tasteSigmas = new java.util.TreeMap<>( config.getModules().get( MODE_TASTE ).getParams() );
			// D36: params "ring.<mode>" = shift of the mode constant for residents of the ŁOM ring (ids dR...), the rest are sigmas
			for ( String key : java.util.List.copyOf( tasteSigmas.keySet() ) ) {
				if ( key.startsWith( "ring." ) ) ringShift.put( key.substring( 5 ), Double.parseDouble( tasteSigmas.remove( key ) ) );
			}
			config.removeModule( MODE_TASTE ); // MATSim rejects config groups without a typed class
			TasteVariationsConfigParameterSet taste = new TasteVariationsConfigParameterSet();
			taste.setVariationsOf( java.util.Set.of( ModeUtilityParameters.Type.constant ) );
			taste.setExcludeSubpopulations( java.util.Set.of( "stale_auto", "tlo", "ciezkie" ) ); // they do not choose a mode
			config.scoring().getScoringParametersPerSubpopulation().values().forEach( p -> p.addParameterSet( taste ) );
		}

		// ---

		return config;
	}

	private static final String MODE_TASTE = "modeTaste";
	private java.util.Map<String, String> tasteSigmas = java.util.Map.of();
	private final java.util.Map<String, Double> ringShift = new java.util.TreeMap<>();

	/** Fixed normal deviation of a mode constant; depends only on person and mode, so it is the same in every run, round and seed. */
	static double taste(String person, String mode, double sigma) {
		return sigma * new java.util.SplittableRandom( ( (long) person.hashCode() << 32 ) ^ mode.hashCode() ).nextGaussian();
	}

	@Override
	protected void prepareScenario(Scenario scenario) {

		if ( !tasteSigmas.isEmpty() ) {
			for ( Person person : scenario.getPopulation().getPersons().values() ) {
				if ( "person".equals( PopulationUtils.getSubpopulation( person ) ) ) {
					java.util.Map<String, java.util.Map<ModeUtilityParameters.Type, Double>> tastes = new java.util.TreeMap<>();
					tasteSigmas.forEach( (mode, sigma) -> tastes.put( mode, java.util.Map.of( ModeUtilityParameters.Type.constant,
							taste( person.getId().toString(), mode, Double.parseDouble( sigma ) )
									+ ( person.getId().toString().startsWith( "dR" ) ? ringShift.getOrDefault( mode, 0.0 ) : 0.0 ) ) ) );
					PersonUtils.setModeTasteVariations( person, tastes );
				}
			}
		}

		// ride as a network mode (routing.networkModes contains ride): passengers use the links open to cars
		if ( scenario.getConfig().routing().getNetworkModes().contains( TransportMode.ride ) ) {
			for ( Link link : scenario.getNetwork().getLinks().values() ) {
				if ( link.getAllowedModes().contains( TransportMode.car ) ) {
					java.util.Set<String> modes = new java.util.HashSet<>( link.getAllowedModes() );
					modes.add( TransportMode.ride );
					link.setAllowedModes( modes );
				}
			}
			// the router needs a vehicle id for every network mode; ride is not simulated, so all passengers share one technical vehicle
			Vehicles vehicles = scenario.getVehicles();
			VehicleType type = VehicleUtils.createVehicleType( Id.create( "ride", VehicleType.class ), TransportMode.ride );
			vehicles.addVehicleType( type );
			Id<Vehicle> rideId = Id.createVehicleId( "ride" );
			vehicles.addVehicle( VehicleUtils.createVehicle( rideId, type ) );
			for ( Person person : scenario.getPopulation().getPersons().values() ) {
				VehicleUtils.insertVehicleIdsIntoPersonAttributes( person, java.util.Map.of( TransportMode.ride, rideId ) );
			}
		}

		// ---

	}

	@Override
	protected void prepareControler(Controler controler) {

		// ride: routed and timed with the congested car travel times, as in MATSim Open Berlin (not simulated in the qsim)
		if ( controler.getConfig().routing().getNetworkModes().contains( TransportMode.ride ) ) {
			controler.addOverridingModule( new AbstractModule() {
				@Override
				public void install() {
					addTravelTimeBinding( TransportMode.ride ).to( networkTravelTime() );
					addTravelDisutilityFactoryBinding( TransportMode.ride ).to( carTravelDisutilityFactoryKey() );
					addControllerListenerBinding().to( org.matsim.lodz.RideTravelTimes.class );
				}
			} );
		}

		if ( org.matsim.lodz.PSimSetup.active( controler.getConfig() ) ) org.matsim.lodz.PSimSetup.prepareControler( controler );

//		controler.addOverridingModule( new OTFVisLiveModule() ) ;
		// R3: dashboardy SimWrapper (TripDashboard, TrafficDashboard...) liczone po ostatniej iteracji
		controler.addOverridingModule( new SimWrapperModule() ) ;

		// L8 M3: Cadyts only when the config has a cadytsCar module (e.g. --config:cadytsCar.calibratedLinks=...); otherwise
		// the run is unchanged. Weight 30 x brainExpBeta as in the MATSim cadyts examples (Flötteröd et al. 2011).
		if ( controler.getConfig().getModules().containsKey( CadytsConfigGroup.GROUP_NAME ) ) {
			controler.addOverridingModule( new CadytsCarModule() ) ;
			controler.setScoringFunctionFactory( new ScoringFunctionFactory() {
				@Inject ScoringParametersForPerson parameters;
				@Inject CadytsContext cadytsContext;
				@Inject Config config;

				@Override
				public ScoringFunction createNewScoringFunction( Person person ) {
					SumScoringFunction sum = new SumScoringFunction();
					ScoringParameters params = parameters.getScoringParameters( person );
					sum.addScoringFunction( new CharyparNagelLegScoring( params, config.transit().getTransitModes() ) );
					sum.addScoringFunction( new CharyparNagelActivityScoring( params ) );
					sum.addScoringFunction( new CharyparNagelAgentStuckScoring( params ) );
					sum.addScoringFunction( new CharyparNagelMoneyScoring( params ) );
					CadytsScoring<Link> cadyts = new CadytsScoring<>( person.getSelectedPlan(), config, cadytsContext );
					cadyts.setWeightOfCadytsCorrection( 30. * config.scoring().getBrainExpBeta() );
					sum.addScoringFunction( cadyts );
					return sum;
				}
			} );
		}


		// ---
	}
}
