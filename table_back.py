#!/usr/bin/env python3
"""
Interactive Table Backup Tool
=============================

User-friendly interface for backing up tables between databases.
Shows all available databases and tables for easy selection.

Features:
- Browse and select from available databases
- Browse and select from available tables
- Interactive backup process
- Professional error handling and logging
"""

import psycopg2
import psycopg2.extras
import logging
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple


class InteractiveTableBackup:
    """
    Interactive table backup system with database and table browsing
    """
    
    def __init__(self):
        self.batch_size = 1000
        self.setup_logging()
        self.load_server_config()
    
    def setup_logging(self):
        """Setup logging for the backup process"""
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file = log_dir / f"interactive_backup_{timestamp}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ],
            force=True
        )
        self.logger = logging.getLogger(__name__)
    
    def load_server_config(self):
        """Load server configuration"""
        config_file = Path("config/simple_backup_config.json")
        
        try:
            if config_file.exists():
                with open(config_file, 'r') as f:
                    config = json.load(f)
                    self.server_config = config.get('server', {})
                    self.logger.info("Server configuration loaded")
            else:
                print("No configuration file found. Please enter server details:")
                self.server_config = self.get_server_config_from_user()
        except Exception as e:
            self.logger.error(f"Failed to load configuration: {e}")
            print("Configuration error. Please enter server details:")
            self.server_config = self.get_server_config_from_user()
    
    def get_server_config_from_user(self) -> Dict:
        """Get server configuration from user input"""
        print("\nSERVER CONFIGURATION")
        print("-" * 30)
        
        config = {
            'host': input("Host: ").strip(),
            'port': int(input("Port (5432): ").strip() or "5432"),
            'username': input("Username: ").strip(),
            'password': input("Password: ").strip()
        }
        
        return config
    
    def get_connection(self, database: str = 'postgres') -> psycopg2.extensions.connection:
        """Get database connection"""
        try:
            conn = psycopg2.connect(
                host=self.server_config['host'],
                port=self.server_config['port'],
                database=database,
                user=self.server_config['username'],
                password=self.server_config['password'],
                connect_timeout=10
            )
            return conn
        except Exception as e:
            self.logger.error(f"Connection failed to {database}: {e}")
            raise
    
    def get_all_databases(self) -> List[str]:
        """Get list of all databases on the server"""
        try:
            conn = self.get_connection('postgres')
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT datname 
                FROM pg_database 
                WHERE datistemplate = false 
                ORDER BY datname
            """)
            
            databases = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            
            return databases
            
        except Exception as e:
            self.logger.error(f"Failed to get databases: {e}")
            return []
    
    def get_all_tables(self, database: str) -> List[Dict]:
        """Get list of all tables in a database with row counts"""
        try:
            conn = self.get_connection(database)
            cursor = conn.cursor()
            
            # Get tables with basic info
            cursor.execute("""
                SELECT 
                    table_name,
                    table_type
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
            
            tables_info = []
            for table_name, table_type in cursor.fetchall():
                try:
                    # Get row count for each table
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    row_count = cursor.fetchone()[0]
                    
                    tables_info.append({
                        'name': table_name,
                        'type': table_type,
                        'rows': row_count
                    })
                except Exception as e:
                    # If we can't get row count, still include the table
                    tables_info.append({
                        'name': table_name,
                        'type': table_type,
                        'rows': 'Unknown'
                    })
            
            cursor.close()
            conn.close()
            
            return tables_info
            
        except Exception as e:
            self.logger.error(f"Failed to get tables from {database}: {e}")
            return []
    
    def display_databases(self, databases: List[str]) -> Optional[str]:
        """Display databases and let user choose"""
        if not databases:
            print("No databases found!")
            return None
        
        print(f"\nAVAILABLE DATABASES ({len(databases)} found):")
        print("-" * 50)
        
        for i, db in enumerate(databases, 1):
            print(f"{i:2d}. {db}")
        
        print(f"{len(databases) + 1:2d}. Cancel")
        print()
        
        while True:
            try:
                choice = input(f"Select database (1-{len(databases) + 1}): ").strip()
                
                if not choice:
                    continue
                
                choice_num = int(choice)
                
                if choice_num == len(databases) + 1:
                    return None
                elif 1 <= choice_num <= len(databases):
                    selected_db = databases[choice_num - 1]
                    print(f"Selected database: {selected_db}")
                    return selected_db
                else:
                    print(f"Please enter a number between 1 and {len(databases) + 1}")
                    
            except ValueError:
                print("Please enter a valid number")
            except KeyboardInterrupt:
                return None
    
    def display_tables(self, database: str, tables: List[Dict]) -> Optional[str]:
        """Display tables and let user choose"""
        if not tables:
            print(f"No tables found in database '{database}'!")
            return None
        
        print(f"\nAVAILABLE TABLES in '{database}' ({len(tables)} found):")
        print("-" * 70)
        print(f"{'No.':<4} {'Table Name':<30} {'Rows':<15} {'Type'}")
        print("-" * 70)
        
        for i, table in enumerate(tables, 1):
            rows_display = f"{table['rows']:,}" if isinstance(table['rows'], int) else str(table['rows'])
            print(f"{i:<4} {table['name']:<30} {rows_display:<15} {table['type']}")
        
        print(f"{len(tables) + 1:<4} Cancel")
        print()
        
        while True:
            try:
                choice = input(f"Select table (1-{len(tables) + 1}): ").strip()
                
                if not choice:
                    continue
                
                choice_num = int(choice)
                
                if choice_num == len(tables) + 1:
                    return None
                elif 1 <= choice_num <= len(tables):
                    selected_table = tables[choice_num - 1]['name']
                    print(f"Selected table: {selected_table}")
                    return selected_table
                else:
                    print(f"Please enter a number between 1 and {len(tables) + 1}")
                    
            except ValueError:
                print("Please enter a valid number")
            except KeyboardInterrupt:
                return None
    
    def backup_table_data(self, source_db: str, dest_db: str, table_name: str) -> bool:
        """Perform the actual table backup"""
        from backup_table import ProfessionalTableBackup
        
        try:
            # Use the professional backup system
            backup_system = ProfessionalTableBackup()
            
            # Prepare source and destination configs
            source_config = {
                'host': self.server_config['host'],
                'port': self.server_config['port'],
                'database': source_db,
                'username': self.server_config['username'],
                'password': self.server_config['password']
            }
            
            dest_config = source_config.copy()
            dest_config['database'] = dest_db
            
            # Perform backup
            return backup_system.backup_table(source_config, dest_config, table_name)
            
        except Exception as e:
            self.logger.error(f"Backup failed: {e}")
            return False
    
    def run_interactive_backup(self):
        """Main interactive backup process"""
        print("INTERACTIVE TABLE BACKUP TOOL")
        print("=" * 60)
        print("Browse databases and tables for easy backup selection")
        print()
        
        try:
            # Test connection
            print("Testing server connection...")
            test_conn = self.get_connection()
            test_conn.close()
            print("✓ Connection successful")
            
            # Step 1: Get all databases
            print("\nLoading databases...")
            databases = self.get_all_databases()
            
            if not databases:
                print("No databases found or connection failed.")
                return False
            
            # Step 2: Select source database
            print("\nSTEP 1: SELECT SOURCE DATABASE")
            source_db = self.display_databases(databases)
            
            if not source_db:
                print("Source database selection cancelled.")
                return False
            
            # Step 3: Get tables from source database
            print(f"\nLoading tables from '{source_db}'...")
            tables = self.get_all_tables(source_db)
            
            if not tables:
                print(f"No tables found in '{source_db}' or connection failed.")
                return False
            
            # Step 4: Select table
            print(f"\nSTEP 2: SELECT TABLE FROM '{source_db}'")
            table_name = self.display_tables(source_db, tables)
            
            if not table_name:
                print("Table selection cancelled.")
                return False
            
            # Step 5: Select destination database
            print(f"\nSTEP 3: SELECT DESTINATION DATABASE")
            print(f"(Table '{table_name}' will be copied here)")
            dest_db = self.display_databases(databases)
            
            if not dest_db:
                print("Destination database selection cancelled.")
                return False
            
            if source_db == dest_db:
                print("\nWarning: Source and destination databases are the same!")
                print("This will overwrite the existing table data.")
                confirm = input("Continue? (y/N): ").strip().lower()
                if confirm not in ['y', 'yes']:
                    print("Backup cancelled.")
                    return False
            
            # Step 6: Confirmation and backup
            print(f"\nBACKUP SUMMARY:")
            print("=" * 40)
            print(f"Source:      {source_db}.{table_name}")
            print(f"Destination: {dest_db}.{table_name}")
            print(f"Server:      {self.server_config['host']}")
            print()
            
            confirm = input("Proceed with backup? (y/N): ").strip().lower()
            if confirm not in ['y', 'yes']:
                print("Backup cancelled by user.")
                return False
            
            # Execute backup
            print("\nExecuting backup...")
            print("=" * 60)
            
            success = self.backup_table_data(source_db, dest_db, table_name)
            
            print("=" * 60)
            if success:
                print("✓ BACKUP COMPLETED SUCCESSFULLY!")
                print(f"  Table '{table_name}' backed up from '{source_db}' to '{dest_db}'")
            else:
                print("✗ BACKUP FAILED!")
                print("  Check the logs for detailed error information")
            
            return success
            
        except KeyboardInterrupt:
            print("\nOperation cancelled by user.")
            return False
        except Exception as e:
            print(f"\nUnexpected error: {e}")
            self.logger.error(f"Unexpected error: {e}")
            return False


def main():
    """Main function"""
    
    try:
        backup_tool = InteractiveTableBackup()
        success = backup_tool.run_interactive_backup()
        
        print(f"\nBackup {'completed' if success else 'failed'}.")
        return success
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nGoodbye!")
        sys.exit(1)
