# Roadmap

This document outlines potential enhancements to the application, organized by category and implementation complexity.

## Column Management

### 1. Drag-and-Drop Column Reordering
- **Description**: Allow users to drag column headers to reorder columns
- **Implementation**: Use QTableWidget's built-in drag-and-drop support for headers
- **Benefits**: Users can customize layout, group related fields together
- **Complexity**: Easy
- **Priority**: High

### 2. Column Resizing & Auto-Fit
- **Description**: 
  - Remember column widths per session
  - Double-click header to auto-fit content
- **Implementation**: Store column widths in settings, implement auto-fit on header double-click
- **Benefits**: Better visibility, less horizontal scrolling
- **Complexity**: Easy
- **Priority**: Medium

### 3. Column Visibility Toggle
- **Description**: Show/hide columns via context menu or toolbar button
- **Implementation**: Track visible columns, add toggle functionality
- **Benefits**: Focus on relevant fields, reduce visual clutter
- **Complexity**: Medium
- **Priority**: Medium

### 4. Column Grouping
- **Description**: Group related columns (e.g., "Address Fields", "Provider Info") with collapse/expand
- **Implementation**: Custom header widget with grouping support
- **Benefits**: Organize many columns into logical sections
- **Complexity**: High
- **Priority**: Low

## Row Operations

### 5. Row Management
- **Description**: 
  - Insert row above/below (keyboard shortcut: Ctrl+Shift+Plus)
  - Delete selected rows (Delete key)
  - Duplicate row
- **Implementation**: Add context menu actions and keyboard shortcuts
- **Benefits**: Faster data entry workflow
- **Complexity**: Easy
- **Priority**: High

### 6. Row Reordering
- **Description**: Drag rows to reorder them
- **Implementation**: Enable row drag-and-drop in QTableWidget
- **Benefits**: Organize data manually
- **Complexity**: Medium
- **Priority**: Low

## Data Entry & Navigation

### 7. Find & Replace
- **Description**: 
  - Find dialog (Ctrl+F)
  - Replace dialog (Ctrl+H)
  - Search across all columns or selected columns
- **Implementation**: Create Find/Replace dialog widget
- **Benefits**: Quick edits, bulk updates
- **Complexity**: Medium
- **Priority**: High

### 8. Cell Navigation
- **Description**: 
  - Tab/Shift+Tab to move between cells
  - Enter to move down, Shift+Enter to move up
  - Arrow keys when not editing
- **Implementation**: Override keyboard event handlers
- **Benefits**: Faster keyboard navigation (Excel-like)
- **Complexity**: Easy
- **Priority**: Medium

### 9. Copy/Paste
- **Description**: 
  - Copy selected cells (Ctrl+C)
  - Paste (Ctrl+V) with smart paste (respect column boundaries)
  - Paste special (values only, skip empty, etc.)
- **Implementation**: Implement clipboard operations with range selection
- **Benefits**: Import from other spreadsheets easily
- **Complexity**: Medium
- **Priority**: High

## Visual Enhancements

### 10. Freeze Panes
- **Description**: Lock first N columns or rows so they stay visible while scrolling
- **Implementation**: Use QTableView with frozen sections or custom implementation
- **Benefits**: Keep headers/identifiers visible while scrolling
- **Complexity**: Medium
- **Priority**: Medium

### 11. Conditional Formatting
- **Description**: Color-code cells based on rules (e.g., highlight empty required fields)
- **Implementation**: Add formatting rules engine
- **Benefits**: Visual data quality checks
- **Complexity**: High
- **Priority**: Low

### 12. Row/Column Highlighting
- **Description**: Highlight entire row/column on hover or selection
- **Implementation**: Custom item delegate or styling
- **Benefits**: Easier to track data across wide tables
- **Complexity**: Easy
- **Priority**: Low

## Data Quality

### 13. Cell Validation
- **Description**: 
  - Real-time validation (e.g., NPI format, date format)
  - Show validation errors with tooltips
- **Implementation**: Add validation rules per column type
- **Benefits**: Catch errors early
- **Complexity**: Medium
- **Priority**: Medium

### 14. Data Type Formatting
- **Description**: Format dates, phone numbers, etc. automatically
- **Implementation**: Add formatters per column type
- **Benefits**: Consistent data entry
- **Complexity**: Medium
- **Priority**: Low

## Workflow Enhancements

### 15. Save/Load Workspace
- **Description**: Save column order, widths, visibility, filters to restore later
- **Implementation**: Store workspace settings in JSON/config file
- **Benefits**: Consistent working environment
- **Complexity**: Medium
- **Priority**: Low

### 16. Multi-Select Cells
- **Description**: 
  - Select ranges (Shift+Click, Ctrl+Click)
  - Bulk operations on selections
- **Implementation**: Enable range selection in QTableWidget
- **Benefits**: Faster bulk edits
- **Complexity**: Easy
- **Priority**: Medium

### 17. Enhanced Undo/Redo Stack
- **Description**: Expand undo beyond copy-up actions to track all edits, deletions, insertions
- **Implementation**: Expand undo system to track all operations
- **Benefits**: Safer experimentation
- **Complexity**: Medium
- **Priority**: Medium

## Implementation Priority Summary

### Quick Wins (Easy to Implement)
1. Column drag-and-drop reordering
2. Row insert/delete (keyboard shortcuts)
3. Find & Replace
4. Column auto-fit (double-click header)
5. Freeze panes (lock first column)

### Medium Complexity
- Column visibility toggle
- Copy/paste with smart paste
- Enhanced undo/redo
- Cell validation

### Higher Complexity
- Column grouping
- Conditional formatting
- Workspace save/load

## Notes

- All improvements should maintain the current spreadsheet-like feel
- Keyboard shortcuts should follow common spreadsheet conventions (Excel/Google Sheets)
- Visual feedback is important for drag-and-drop operations
- Consider performance implications for large datasets (1000+ rows)

