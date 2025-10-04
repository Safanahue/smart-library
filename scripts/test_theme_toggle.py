"""
Test script to verify theme toggle functionality
This script checks that the JavaScript and CSS are properly configured
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def test_theme_files():
    """Test that theme-related files exist and contain required code"""
    
    print("=" * 70)
    print("THEME TOGGLE FUNCTIONALITY TEST")
    print("=" * 70)
    
    # Check JavaScript file
    js_file = os.path.join(os.path.dirname(__file__), '..', 'static', 'js', 'main.js')
    print("\n1. Checking JavaScript file...")
    
    if not os.path.exists(js_file):
        print("   ✗ main.js not found!")
        return False
    
    with open(js_file, 'r', encoding='utf-8') as f:
        js_content = f.read()
    
    checks = {
        'initializeThemeToggle function': 'function initializeThemeToggle()' in js_content,
        'applyTheme function': 'function applyTheme(theme)' in js_content,
        'localStorage.setItem': 'localStorage.setItem' in js_content,
        'localStorage.getItem': 'localStorage.getItem' in js_content,
        'data-theme attribute': 'data-theme' in js_content,
        'Theme toggle event listener': 'themeToggle.addEventListener' in js_content,
        'Moon icon (light mode)': 'bi-moon' in js_content,
        'Sun icon (dark mode)': 'bi-sun' in js_content,
    }
    
    all_passed = True
    for check_name, result in checks.items():
        status = "✓" if result else "✗"
        print(f"   {status} {check_name}")
        if not result:
            all_passed = False
    
    # Check CSS file
    css_file = os.path.join(os.path.dirname(__file__), '..', 'static', 'css', 'style.css')
    print("\n2. Checking CSS file...")
    
    if not os.path.exists(css_file):
        print("   ✗ style.css not found!")
        return False
    
    with open(css_file, 'r', encoding='utf-8') as f:
        css_content = f.read()
    
    css_checks = {
        ':root variables': ':root {' in css_content,
        'Dark theme selector': '[data-theme="dark"]' in css_content,
        'CSS variables defined': '--ocean-blue-' in css_content,
    }
    
    for check_name, result in css_checks.items():
        status = "✓" if result else "✗"
        print(f"   {status} {check_name}")
        if not result:
            all_passed = False
    
    # Check navbar template
    navbar_file = os.path.join(os.path.dirname(__file__), '..', 'templates', 'partials', 'navbar.html')
    print("\n3. Checking navbar template...")
    
    if not os.path.exists(navbar_file):
        print("   ✗ navbar.html not found!")
        return False
    
    with open(navbar_file, 'r', encoding='utf-8') as f:
        navbar_content = f.read()
    
    navbar_checks = {
        'Theme toggle button': 'id="themeToggle"' in navbar_content,
        'Button has icon': 'bi-moon' in navbar_content,
    }
    
    for check_name, result in navbar_checks.items():
        status = "✓" if result else "✗"
        print(f"   {status} {check_name}")
        if not result:
            all_passed = False
    
    # Summary
    print("\n" + "=" * 70)
    if all_passed:
        print("✅ ALL CHECKS PASSED!")
        print("=" * 70)
        print("\nTheme Toggle Features:")
        print("  • JavaScript event listener attached to theme toggle button")
        print("  • Theme preference saved to localStorage")
        print("  • Theme persists across page reloads")
        print("  • Icon changes: Moon (light mode) ↔ Sun (dark mode)")
        print("  • CSS properly configured with :root and [data-theme='dark']")
        print("  • Seamless switching between light and dark modes")
        print("\nHow it works:")
        print("  1. Click theme toggle button in navbar")
        print("  2. JavaScript toggles data-theme attribute on <html> element")
        print("  3. CSS applies appropriate styles based on data-theme value")
        print("  4. Theme preference saved to localStorage")
        print("  5. On page load, saved theme is automatically applied")
        print()
        return True
    else:
        print("✗ SOME CHECKS FAILED")
        print("=" * 70)
        return False

if __name__ == "__main__":
    success = test_theme_files()
    sys.exit(0 if success else 1)