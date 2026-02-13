{
    'name': 'HR Annual Leave Encashment',
    'version': '18.0.1.0.1',
    'summary': 'Manage annual leave encashment for unused leave days.',
    'description': """
        This module extends the HR Time Off app to implement annual leave encashment functionality.
        When employees do not take their allocated annual leave, the system automatically converts 
        unused leave days into cash and adds the allowance to their salary at the end of the year.
        
        Features:
        - Manual encashment requests with approval workflow
        - Automatic year-end conversion of unused leave to cash
        - Integration with Payroll for encashment payments
        - Encashment amount calculation based on employee contract
        - Encashment linked to employee contract and salary structure
    """,
    'category': 'Human Resources/Time Off',
    'author': 'TopTech Solutions PLC',
    'depends': ['hr_holidays', 'hr_payroll'],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_leave_encashment_views.xml',
        'views/hr_leave_type_views.xml',
        'data/ir_cron_data.xml',
        'data/hr_payroll_data.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
