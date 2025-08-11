"""
Command Line Interface for PyBitcoin.

This module provides the main entry point for the PyBitcoin application.
"""

import click
import logging
import sys
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


@click.group()
@click.option('--debug/--no-debug', default=False, help='Enable debug logging')
@click.option('--config', '-c', type=click.Path(exists=True), help='Configuration file path')
@click.pass_context
def cli(ctx, debug, config):
    """PyBitcoin - Python implementation of Bitcoin v0.1.5"""
    
    # Configure logging
    log_level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Ensure that ctx.obj exists and is a dict
    ctx.ensure_object(dict)
    ctx.obj['debug'] = debug
    ctx.obj['config'] = config


@cli.command()
@click.option('--port', '-p', default=8333, help='Port to listen on')
@click.option('--datadir', '-d', default='./data', help='Data directory')
@click.pass_context
def node(ctx, port, datadir):
    """Start a Bitcoin node"""
    click.echo(f"🚀 Starting PyBitcoin node on port {port}")
    click.echo(f"📁 Data directory: {datadir}")
    
    if ctx.obj['debug']:
        click.echo("🐛 Debug mode enabled")
    
    # TODO: Implement node startup
    click.echo("⚠️  Node implementation not yet complete")


@cli.command()
@click.option('--threads', '-t', default=1, help='Number of mining threads')
@click.option('--address', '-a', help='Mining reward address')
@click.pass_context
def mine(ctx, threads, address):
    """Start mining"""
    click.echo(f"⛏️  Starting mining with {threads} threads")
    
    if address:
        click.echo(f"💰 Mining rewards to: {address}")
    
    # TODO: Implement mining
    click.echo("⚠️  Mining implementation not yet complete")


@cli.command()
@click.pass_context
def wallet(ctx):
    """Wallet operations"""
    click.echo("💼 PyBitcoin Wallet")
    
    # TODO: Implement wallet operations
    click.echo("⚠️  Wallet implementation not yet complete")


@cli.command()
def demo():
    """Run the PyBitcoin demonstration"""
    click.echo("🎬 Running PyBitcoin demonstration...")
    
    try:
        from demo import demo_basic_functionality
        demo_basic_functionality()
    except ImportError:
        click.echo("❌ Demo module not found. Run from project root directory.")
    except Exception as e:
        click.echo(f"❌ Demo failed: {e}")


@cli.command()
def version():
    """Show version information"""
    try:
        from pybitcoin import __version__
        click.echo(f"PyBitcoin version {__version__}")
    except ImportError:
        click.echo("PyBitcoin version unknown (development)")
    
    click.echo("Based on Bitcoin v0.1.5 by Satoshi Nakamoto")
    click.echo("Python implementation with modern software engineering practices")


def main():
    """Main entry point for the pybitcoin CLI."""
    cli()


if __name__ == '__main__':
    cli()