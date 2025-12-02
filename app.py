from flask import Flask, request, render_template, redirect, url_for
from base32 import encodeToBase32, decodeFromBase32

import threading
import rclpy
from rclpy.node import Node
from std_msgs.msg import String as RosString  # Use RosString to avoid conflict
import time

app = Flask(__name__, template_folder='templates')


def group_string(data_string: str,
                 group_size: int = 3,
                 separator: str = '-') -> str:
    """Groups a string into substrings separated by a dash."""
    if group_size <= 0:
        return data_string

    result = []
    for i in range(0, len(data_string), group_size):
        result.append(data_string[i:i + group_size])
    return separator.join(result)


# Use a thread-safe object to store the latest serial number received
class RosDataStore:

    def __init__(self):
        self.serial_number = ""
        self.lock = threading.Lock()


ROS_DATA = RosDataStore()


class SerialSubscriberNode(Node):

    def __init__(self):
        super().__init__('serial_subscriber_node')
        # Subscribe to the topic publishing the serial number string
        self.subscription = self.create_subscription(RosString, '/serial',
                                                     self.serial_callback, 10)
        self.get_logger().info('Serial Subscriber Node Initialized.')

    def serial_callback(self, msg):
        global ROS_DATA
        with ROS_DATA.lock:
            # The serial is assumed to be a 10-digit number string
            ROS_DATA.serial_number = msg.data.strip()
            self.get_logger().info(
                f'Received new serial: {ROS_DATA.serial_number}')


class Ros2Thread(threading.Thread):

    def __init__(self, node):
        super().__init__()
        self.node = node

    def run(self):
        #rclpy.init(args=None)
        # We need a dedicated executor to keep the subscription alive while the Flask app runs
        executor = rclpy.executors.SingleThreadedExecutor()
        executor.add_node(self.node)
        executor.spin()
        self.node.destroy_node()
        rclpy.shutdown()


# Root redirection
@app.route('/', methods=['GET'])
def index():
    return redirect(url_for('encode_page'))


# Encoding Route
@app.route('/encode', methods=['GET', 'POST'])
def encode_page():
    context = {}
    if request.method == 'POST':
        serial_input = request.form['serial_input'].strip()
        context['input_value'] = serial_input

        if not serial_input.isdigit() or len(serial_input) > 10:
            context[
                'error'] = "Input must be a numerical value up to 10 digits."
        else:
            try:
                number_to_encode = int(serial_input)
                encoded_id = encodeToBase32(number_to_encode)

                context['encoded_id'] = group_string(encoded_id)
                context['checksum_char'] = encoded_id[-1]

            except ValueError as e:
                context['error'] = str(e)

    return render_template('encode.html', **context)


# Decoding/Validation Route
@app.route('/decode', methods=['GET', 'POST'])
def decode_page():
    context = {}
    if request.method == 'POST':
        base32_input = request.form['base32_input'].strip()
        context['input_value'] = base32_input

        if not base32_input:
            context['error'] = "Please enter an alphanumeric ID."
        else:
            try:
                print(f"Input = {base32_input}")
                decoded_result = decodeFromBase32(base32_input)
                context['decoded_result'] = decoded_result
                print(f"Output = {decoded_result}")
            except ValueError as e:
                context['error'] = str(e)

    return render_template('decode.html', **context)


@app.route('/wait_and_encode', methods=['GET'])
def wait_and_encode_page():
    return render_template('wait_and_encode.html')


@app.route('/trigger_ros_read', methods=['POST'])
def trigger_ros_read():
    global ROS_DATA
    with ROS_DATA.lock:
        ROS_DATA.serial_number = ""

    TIMEOUT_SEC = 10.0
    start_time = rclpy.clock.Clock().now().nanoseconds / 1e9

    while rclpy.ok() and (rclpy.clock.Clock().now().nanoseconds / 1e9 -
                          start_time) < TIMEOUT_SEC:
        rclpy.spin_once(ROS_NODE, timeout_sec=0.1)

        with ROS_DATA.lock:
            if ROS_DATA.serial_number and len(
                    ROS_DATA.serial_number.replace('-', '')) == 10:
                return redirect(
                    url_for('success_page', serial=ROS_DATA.serial_number))
        time.sleep(0.05)
    return redirect(
        url_for('wait_and_encode_page',
                error="Timeout waiting for 10-digit serial on ROS topic."))


@app.route('/success', methods=['GET'])
def success_page():
    serial_input = request.args.get('serial', '')
    context = {'input_value': serial_input}

    clean_serial = serial_input.replace('-', '').strip()

    if not clean_serial.isdigit() or len(clean_serial) != 10:
        context[
            'error'] = f"Invalid Data Received: '{clean_serial}' is not a valid 10-digit serial."
    else:
        try:
            number_to_encode = int(clean_serial)
            raw_encoded_id = encodeToBase32(number_to_encode)
            context['encoded_id'] = group_string(raw_encoded_id)
            context['checksum_char'] = raw_encoded_id[-1]
            context['success'] = True
        except ValueError as e:
            context['error'] = str(e)

    return render_template('success.html', **context)


if __name__ == '__main__':
    rclpy.init(args=None)
    # Initialize and start the ROS 2 thread immediately
    ROS_NODE = SerialSubscriberNode()
    ROS_THREAD = Ros2Thread(ROS_NODE)
    ROS_THREAD.start()

    app.run(host='0.0.0.0', port=5000, debug=True)
