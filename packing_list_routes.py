"""
Smart Packing List Generator - Flask Routes
Add these routes to your existing app.py file

Integration Instructions:
1. Import the packing list utilities at the top of app.py:
   from packing_list_utils import *
   
2. Run the migration script once to create tables:
   python packing_list_migration.py
   
3. Add these routes to your app.py file
"""

from flask import render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import login_required, current_user
import sqlite3
from datetime import datetime
import os

# Import packing list utilities
from packing_list_utils import (
    generate_smart_packing_list,
    get_packing_list_with_items,
    toggle_item_checked,
    add_custom_item_to_list,
    remove_item_from_list,
    get_user_packing_lists,
    export_packing_list_pdf
)

# ===== ADD THESE ROUTES TO YOUR app.py =====

@app.route('/packing_lists')
@login_required
def packing_lists():
    """View all packing lists for current user"""
    lists = get_user_packing_lists(current_user.id)
    return render_template('packing_lists.html', packing_lists=lists)

@app.route('/create_packing_list', methods=['GET', 'POST'])
@login_required
def create_packing_list():
    """Create a new smart packing list"""
    if request.method == 'POST':
        # Get form data
        destination = request.form['destination']
        trip_type = request.form['trip_type']
        start_date = request.form['start_date']
        end_date = request.form['end_date']
        itinerary_id = request.form.get('itinerary_id')  # Optional: link to existing itinerary
        
        try:
            # Generate smart packing list
            packing_list_id, weather_type, temp_range = generate_smart_packing_list(
                user_id=current_user.id,
                itinerary_id=itinerary_id,
                destination=destination,
                trip_type=trip_type,
                start_date=start_date,
                end_date=end_date
            )
            
            flash(f'✅ Smart packing list created for {destination}! Weather forecast: {weather_type.title()} ({temp_range})', 'success')
            return redirect(url_for('view_packing_list', list_id=packing_list_id))
            
        except Exception as e:
            flash(f'Error creating packing list: {str(e)}', 'danger')
            return redirect(url_for('create_packing_list'))
    
    # GET request: Show form
    conn = get_db_connection()
    try:
        # Get user's itineraries for optional linking
        itineraries = conn.execute('''
            SELECT i.id, d.name as destination, i.days
            FROM itineraries i
            JOIN destinations d ON i.destination_id = d.id
            WHERE i.user_id = ?
            ORDER BY i.id DESC
        ''', (current_user.id,)).fetchall()
        
        return render_template('create_packing_list.html', itineraries=itineraries)
    finally:
        conn.close()

@app.route('/packing_list/<int:list_id>')
@login_required
def view_packing_list(list_id):
    """View a specific packing list with all items"""
    data = get_packing_list_with_items(list_id)
    
    if not data:
        flash('Packing list not found', 'danger')
        return redirect(url_for('packing_lists'))
    
    # Security check: ensure user owns this list
    if data['details']['user_id'] != current_user.id:
        flash('Access denied', 'danger')
        return redirect(url_for('packing_lists'))
    
    # Calculate days until trip
    start_date = datetime.strptime(data['details']['start_date'], '%Y-%m-%d')
    days_until = (start_date - datetime.now()).days
    
    return render_template('view_packing_list.html', 
                          data=data, 
                          days_until=days_until,
                          categories=sorted(data['items_by_category'].keys()))

@app.route('/api/toggle_item/<int:item_id>', methods=['POST'])
@login_required
def api_toggle_item(item_id):
    """API endpoint to toggle item checked status"""
    success = toggle_item_checked(item_id)
    
    if success:
        return jsonify({'status': 'success', 'message': 'Item updated'})
    else:
        return jsonify({'status': 'error', 'message': 'Failed to update item'}), 400

@app.route('/api/add_custom_item/<int:list_id>', methods=['POST'])
@login_required
def api_add_custom_item(list_id):
    """API endpoint to add custom item to packing list"""
    data = request.json
    
    item_id = add_custom_item_to_list(
        packing_list_id=list_id,
        category=data.get('category', 'Other'),
        item_name=data['item_name'],
        quantity=data.get('quantity', 1),
        notes=data.get('notes', '')
    )
    
    if item_id:
        return jsonify({'status': 'success', 'item_id': item_id})
    else:
        return jsonify({'status': 'error', 'message': 'Failed to add item'}), 400

@app.route('/api/remove_item/<int:item_id>', methods=['POST'])
@login_required
def api_remove_item(item_id):
    """API endpoint to remove item from packing list"""
    success = remove_item_from_list(item_id)
    
    if success:
        return jsonify({'status': 'success'})
    else:
        return jsonify({'status': 'error', 'message': 'Failed to remove item'}), 400

@app.route('/packing_list/<int:list_id>/export_pdf')
@login_required
def export_packing_list(list_id):
    """Export packing list as PDF"""
    data = get_packing_list_with_items(list_id)
    
    if not data or data['details']['user_id'] != current_user.id:
        flash('Access denied', 'danger')
        return redirect(url_for('packing_lists'))
    
    # Generate PDF
    output_path = f'/tmp/packing_list_{list_id}.pdf'
    success = export_packing_list_pdf(list_id, output_path)
    
    if success:
        return send_file(output_path, 
                        as_attachment=True, 
                        download_name=f'packing_list_{data["details"]["destination"]}.pdf',
                        mimetype='application/pdf')
    else:
        flash('PDF export requires reportlab library. Install with: pip install reportlab', 'warning')
        return redirect(url_for('view_packing_list', list_id=list_id))

@app.route('/packing_list/<int:list_id>/delete', methods=['POST'])
@login_required
def delete_packing_list(list_id):
    """Delete a packing list"""
    conn = get_db_connection()
    try:
        # Verify ownership
        packing_list = conn.execute(
            'SELECT user_id FROM packing_lists WHERE id = ?', 
            (list_id,)
        ).fetchone()
        
        if not packing_list or packing_list['user_id'] != current_user.id:
            flash('Access denied', 'danger')
            return redirect(url_for('packing_lists'))
        
        # Delete (cascade will handle items)
        conn.execute('DELETE FROM packing_lists WHERE id = ?', (list_id,))
        conn.commit()
        
        flash('Packing list deleted successfully', 'success')
        return redirect(url_for('packing_lists'))
        
    except Exception as e:
        flash(f'Error deleting packing list: {str(e)}', 'danger')
        return redirect(url_for('packing_lists'))
    finally:
        conn.close()

# ===== INTEGRATION WITH EXISTING ITINERARY FEATURE =====

# MODIFY YOUR EXISTING plan_itinerary route to include packing list creation:
# Add this code after successfully creating an itinerary (around line 364 in your app.py):

"""
After this line in plan_itinerary():
    flash(f"Itinerary for {destination_name} planned successfully (ID: {itinerary_id}).", 'success')

Add:
    # Automatically create packing list if dates are provided
    if 'start_date' in request.form and 'end_date' in request.form:
        try:
            start_date = request.form['start_date']
            end_date = request.form['end_date']
            
            # Determine trip type from destination
            trip_type = 'city'  # default
            dest_types = conn.execute('SELECT type FROM destinations WHERE id = ?', (destination_id,)).fetchone()
            if dest_types:
                trip_type = dest_types['type']
            
            packing_list_id, weather_type, temp_range = generate_smart_packing_list(
                user_id=current_user.id,
                itinerary_id=itinerary_id,
                destination=destination_name,
                trip_type=trip_type,
                start_date=start_date,
                end_date=end_date
            )
            
            flash(f'📦 Smart packing list created! Weather: {weather_type.title()} ({temp_range})', 'info')
            
        except Exception as e:
            print(f"Could not auto-create packing list: {e}")
"""
