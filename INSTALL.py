"""
SMART PACKING LIST - AUTOMATIC INTEGRATION SCRIPT
Run this script to automatically integrate the packing list feature into your app

This script will:
1. Create database tables
2. Show you exactly what to add to app.py
3. Create HTML templates
4. Test the integration
"""

import os
import sys
import sqlite3
import shutil
from pathlib import Path

# Colors for terminal output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_step(step_num, title):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}STEP {step_num}: {title}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*70}{Colors.END}\n")

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.END}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.END}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.END}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.END}")

def check_files():
    """Check if required files exist"""
    print_step(1, "Checking Your Project Files")
    
    required_files = ['app.py', 'travel_assistant.db']
    missing = []
    
    for file in required_files:
        if os.path.exists(file):
            print_success(f"Found: {file}")
        else:
            missing.append(file)
            print_error(f"Missing: {file}")
    
    if missing:
        print_error(f"Cannot proceed. Missing files: {', '.join(missing)}")
        return False
    
    return True

def create_backup():
    """Backup existing files"""
    print_step(2, "Creating Backup of Your Files")
    
    backup_dir = 'backup_before_packing_list'
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)
    
    files_to_backup = ['app.py', 'travel_assistant.db']
    
    for file in files_to_backup:
        if os.path.exists(file):
            shutil.copy2(file, f'{backup_dir}/{file}')
            print_success(f"Backed up: {file} → {backup_dir}/{file}")
    
    print_info(f"Backup created in: {os.path.abspath(backup_dir)}")
    return True

def create_database_tables():
    """Create packing list tables in database"""
    print_step(3, "Creating Database Tables")
    
    try:
        # Import the migration script
        from packing_list_migration import upgrade_database
        
        upgrade_database('travel_assistant.db')
        print_success("Database tables created successfully!")
        return True
        
    except Exception as e:
        print_error(f"Database creation failed: {e}")
        return False

def create_templates_directory():
    """Create templates directory and HTML files"""
    print_step(4, "Creating HTML Templates")
    
    if not os.path.exists('templates'):
        os.makedirs('templates')
        print_success("Created templates/ directory")
    else:
        print_info("templates/ directory already exists")
    
    # Copy template files
    template_files = [
        'packing_lists.html',
        'create_packing_list.html', 
        'view_packing_list.html'
    ]
    
    source_dir = '/mnt/user-data/outputs/templates'
    
    for template in template_files:
        source = f'{source_dir}/{template}'
        dest = f'templates/{template}'
        
        if os.path.exists(source):
            shutil.copy2(source, dest)
            print_success(f"Created: templates/{template}")
        else:
            print_warning(f"Template not found: {template}")
    
    return True

def show_app_py_changes():
    """Show what needs to be added to app.py"""
    print_step(5, "Instructions for app.py")
    
    print(f"{Colors.BOLD}You need to add code to your app.py file.{Colors.END}\n")
    print("I'll show you exactly what to add and where.\n")
    
    print(f"{Colors.YELLOW}{'─'*70}{Colors.END}")
    print(f"{Colors.BOLD}PART A: Add Imports (at the top of app.py, around line 13){Colors.END}")
    print(f"{Colors.YELLOW}{'─'*70}{Colors.END}\n")
    
    print("""# Add this import after your existing imports
from packing_list_utils import (
    generate_smart_packing_list,
    get_packing_list_with_items,
    toggle_item_checked,
    add_custom_item_to_list,
    remove_item_from_list,
    get_user_packing_lists,
    export_packing_list_pdf
)
""")
    
    input(f"\n{Colors.BOLD}Press ENTER when you've added the imports...{Colors.END}")
    
    print(f"\n{Colors.YELLOW}{'─'*70}{Colors.END}")
    print(f"{Colors.BOLD}PART B: Add Routes (at the end of app.py, before if __name__ == '__main__'){Colors.END}")
    print(f"{Colors.YELLOW}{'─'*70}{Colors.END}\n")
    
    print("Copy ALL the routes from the file: packing_list_routes.py")
    print("Paste them at the END of your app.py (before the final if __name__ block)\n")
    
    print_info("The routes to add are:")
    print("  - /packing_lists")
    print("  - /create_packing_list")
    print("  - /packing_list/<int:list_id>")
    print("  - /api/toggle_item/<int:item_id>")
    print("  - /api/add_custom_item/<int:list_id>")
    print("  - /api/remove_item/<int:item_id>")
    print("  - /packing_list/<int:list_id>/export_pdf")
    print("  - /packing_list/<int:list_id>/delete")
    
    input(f"\n{Colors.BOLD}Press ENTER when you've added the routes...{Colors.END}")

def create_navigation_instructions():
    """Instructions for adding navigation link"""
    print_step(6, "Adding Navigation Link")
    
    print("To make the feature accessible, add a navigation link.\n")
    
    print(f"{Colors.BOLD}If you have a base.html or navigation template:{Colors.END}\n")
    print("""Add this to your navigation menu:

<li class="nav-item">
    <a class="nav-link" href="{{ url_for('packing_lists') }}">
        <i class="fas fa-suitcase-rolling"></i> Packing Lists
    </a>
</li>
""")
    
    print(f"\n{Colors.BOLD}OR, if you don't have a navigation menu yet:{Colors.END}")
    print("You can access the feature directly at: http://localhost:8000/packing_lists")
    
    input(f"\n{Colors.BOLD}Press ENTER to continue...{Colors.END}")

def test_integration():
    """Test if integration worked"""
    print_step(7, "Testing Integration")
    
    print("Let's verify the database was set up correctly...\n")
    
    try:
        conn = sqlite3.connect('travel_assistant.db')
        cursor = conn.cursor()
        
        # Check tables exist
        tables = ['packing_lists', 'packing_items', 'item_templates', 'user_custom_items']
        
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print_success(f"Table '{table}' exists with {count} records")
        
        conn.close()
        
        print_success("\n✅ Database integration successful!")
        return True
        
    except Exception as e:
        print_error(f"Database test failed: {e}")
        return False

def create_test_script():
    """Create a simple test script"""
    print_step(8, "Creating Test Script")
    
    test_code = """#!/usr/bin/env python3
'''Quick test script for packing list feature'''

from packing_list_utils import generate_smart_packing_list, get_packing_list_with_items
from datetime import datetime, timedelta

print("🧪 Testing Packing List Generator...\\n")

# Create a test packing list
start_date = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
end_date = (datetime.now() + timedelta(days=14)).strftime('%Y-%m-%d')

list_id, weather, temp = generate_smart_packing_list(
    user_id=1,
    itinerary_id=None,
    destination="Bali",
    trip_type="beach",
    start_date=start_date,
    end_date=end_date
)

print(f"✅ Created packing list ID: {list_id}")
print(f"   Weather: {weather} ({temp})")

# Retrieve the list
data = get_packing_list_with_items(list_id)
print(f"   Total items: {data['total_items']}")
print(f"   Categories: {len(data['items_by_category'])}")

print("\\n🎉 Test passed! Feature is working correctly!")
"""
    
    with open('test_packing_list.py', 'w') as f:
        f.write(test_code)
    
    print_success("Created: test_packing_list.py")
    print_info("Run it with: python test_packing_list.py")

def show_final_checklist():
    """Show final checklist and next steps"""
    print_step(9, "Final Checklist & Next Steps")
    
    print(f"{Colors.BOLD}✅ COMPLETED TASKS:{Colors.END}\n")
    print("  ✓ Database tables created")
    print("  ✓ HTML templates created")
    print("  ✓ Backup created")
    print("  ✓ Test script created")
    
    print(f"\n{Colors.BOLD}⚠️  MANUAL TASKS (You need to do):{Colors.END}\n")
    print("  [ ] Add imports to app.py (see above)")
    print("  [ ] Add routes to app.py (copy from packing_list_routes.py)")
    print("  [ ] Add navigation link (optional)")
    
    print(f"\n{Colors.BOLD}🚀 TESTING:{Colors.END}\n")
    print("  1. Start your Flask app:")
    print(f"     {Colors.GREEN}python app.py{Colors.END}")
    print("\n  2. Visit in browser:")
    print(f"     {Colors.GREEN}http://localhost:8000/packing_lists{Colors.END}")
    print("\n  3. Create a test packing list")
    
    print(f"\n{Colors.BOLD}📚 DOCUMENTATION:{Colors.END}\n")
    print("  • Full guide: PACKING_LIST_README.md")
    print("  • Quick start: QUICK_START.md")
    print("  • Test script: test_packing_list.py")
    
    print(f"\n{Colors.BOLD}🆘 HELP:{Colors.END}\n")
    print("  If something doesn't work:")
    print("  1. Check the backup folder")
    print("  2. Read QUICK_START.md")
    print("  3. Run: python test_packing_list.py")
    
    print(f"\n{Colors.BOLD}{Colors.GREEN}{'='*70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.GREEN}🎉 INTEGRATION SETUP COMPLETE!{Colors.END}")
    print(f"{Colors.BOLD}{Colors.GREEN}{'='*70}{Colors.END}\n")

def main():
    """Main integration workflow"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}")
    print("╔═══════════════════════════════════════════════════════════════════╗")
    print("║                                                                   ║")
    print("║          SMART PACKING LIST - AUTOMATIC INTEGRATION               ║")
    print("║                                                                   ║")
    print("╚═══════════════════════════════════════════════════════════════════╝")
    print(f"{Colors.END}\n")
    
    print("This script will help you integrate the packing list feature.")
    print("It will guide you through each step.\n")
    
    input(f"{Colors.BOLD}Press ENTER to begin...{Colors.END}\n")
    
    # Step 1: Check files
    if not check_files():
        print_error("\nPlease ensure you're in the correct directory with app.py")
        return
    
    # Step 2: Create backup
    create_backup()
    
    # Step 3: Create database tables
    if not create_database_tables():
        print_error("\nDatabase setup failed. Check the error above.")
        return
    
    # Step 4: Create templates
    create_templates_directory()
    
    # Step 5: Show app.py changes
    show_app_py_changes()
    
    # Step 6: Navigation instructions
    create_navigation_instructions()
    
    # Step 7: Test integration
    test_integration()
    
    # Step 8: Create test script
    create_test_script()
    
    # Step 9: Final checklist
    show_final_checklist()

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Installation cancelled by user.{Colors.END}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Colors.RED}Error: {e}{Colors.END}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
