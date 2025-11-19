# adminpanel/management/commands/setup_ip_restrictions.py
from django.core.management.base import BaseCommand
from core.models.ip_models import IPRestrictionConfig, AllowedIP


class Command(BaseCommand):
    help = 'Setup initial IP restrictions configuration'
    
    def handle(self, *args, **options):
        # Create default configuration
        config, created = IPRestrictionConfig.objects.get_or_create(
            pk=1,
            defaults={
                'enabled': 'ENABLED',
                'block_message': 'Your IP address is not authorized to access the admin panel.'
            }
        )
        
        if created:
            self.stdout.write(
                self.style.SUCCESS('Successfully created IP restriction configuration')
            )
        else:
            self.stdout.write('IP restriction configuration already exists')
        
        # Add localhost to allowed IPs if not exists
        localhost_ip, created = AllowedIP.objects.get_or_create(
            ip_address='127.0.0.1',
            defaults={
                'ip_type': 'SINGLE',
                'description': 'Localhost',
                'is_active': True
            }
        )
        
        if created:
            self.stdout.write(
                self.style.SUCCESS('Added localhost to allowed IPs')
            )
        
        self.stdout.write(
            self.style.SUCCESS('IP restrictions setup completed')
        )