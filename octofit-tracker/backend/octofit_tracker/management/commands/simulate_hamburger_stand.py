from django.core.management.base import BaseCommand

from octofit_tracker.hamburger_stand_simulator import HamburgerStandSimulator


class Command(BaseCommand):
    help = "Run the real-time hamburger stand simulator."

    def add_arguments(self, parser):
        parser.add_argument(
            "--second-duration",
            type=float,
            default=1.0,
            help="Length of each simulation second in real seconds (default: 1).",
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=None,
            help="Optional random seed for reproducible order patterns.",
        )

    def handle(self, *args, **options):
        simulator = HamburgerStandSimulator(seed=options["seed"])
        simulator.run(second_duration=options["second_duration"], display=True)
