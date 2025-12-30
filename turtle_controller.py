#!/usr/bin/env python3
import rclpy
import math
from rclpy.node import Node
from turtlesim.msg import Pose
from geometry_msgs.msg import Twist
from my_robot_interfaces.msg import Turtle, TurtleArray
from my_robot_interfaces.srv import CatchTurtle
from turtlesim.srv import Kill
from functools import partial

class TurtleControllerNode(Node): # MODIFY NAME
    def __init__(self):
        super().__init__("turtle_controller")
        self.catch_turtle_client_ = self.create_client(
            CatchTurtle,
            'catch_turtle'
        )
        self.turtle_to_catch = None
        self.pose_: Pose = None
        self.catch_closest= True
        self.sub_alive_turtles = self.create_subscription(
            TurtleArray,
            'live_turtles',
            self.callback_alive_turtles,
            10
        )
        self.cmd_vel_publisher = self.create_publisher(
            Twist,
            'turtle1/cmd_vel',
            10
        )
        self.pose_subscription = self.create_subscription(
            Pose,
            'turtle1/pose',
            self.callback_pose,
            10
        )
        self.control_timer = self.create_timer(0.01, self.control_loop)
    def callback_pose(self, pose: Pose):
        self.pose_ = pose
    
    def callback_alive_turtles(self, msg: TurtleArray):
        if not msg.turtles:
            return
        if len(msg.turtles) < 1:
            return
        if self.catch_closest:
            closest_turtle = None
            closest_turtle_distance = None
            for turtle in msg.turtles:
                sidt_x = turtle.x - self.pose_.x
                sidt_y = turtle.y - self.pose_.y   
                distance = math.sqrt(sidt_x**2 + sidt_y**2)
                if closest_turtle is None or distance < closest_turtle_distance:
                    closest_turtle = turtle
                    closest_turtle_distance = distance
            self.turtle_to_catch = closest_turtle

        else:
            self.turtle_to_catch = msg.turtles[0]
        self.target_x = self.turtle_to_catch.x
        self.target_y = self.turtle_to_catch.y

    def control_loop(self):
        if self.pose_ == None or self.turtle_to_catch == None:
            return
        sidt_x = self.target_x - self.pose_.x
        sidt_y = self.target_y - self.pose_.y   
        distance = math.sqrt(sidt_x**2 + sidt_y**2)
        cmd =Twist()
        if distance < 0.5:
            cmd.linear.x = 0.0
            cmd.angular.z = 0.0
            self.call_catch_turtle_service(self.turtle_to_catch.name) 
            self.turtle_to_catch = None  
        else:
            angle_to_target = math.atan2(sidt_y, sidt_x)
            angle_diff = angle_to_target - self.pose_.theta
            if angle_diff > math.pi:
                angle_diff -= 2 * math.pi
            elif angle_diff < -math.pi:
                angle_diff += 2 * math.pi
            cmd.linear.x =  2* distance
            cmd.angular.z = 4* angle_diff 
        
        self.cmd_vel_publisher.publish(cmd)
    def call_catch_turtle_service(self, turtle_name):
        while not self.catch_turtle_client_.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')

        request = CatchTurtle.Request()
        request.name = turtle_name
        future = self.catch_turtle_client_.call_async(request)
        future.add_done_callback(
            partial(self.callback_catch_turtle_service, turtle_name=turtle_name))
    def callback_catch_turtle_service(self, future, turtle_name):
        response: CatchTurtle.Response = future.result()
        if response.success:
            self.get_logger().info(f"Successfully caught turtle: {turtle_name}")
            self.turtle_to_catch = None
        else:
            self.get_logger().info(f"Failed to catch turtle: {turtle_name}")
def main(args=None):
    rclpy.init(args=args)
    node = TurtleControllerNode() # MODIFY NAME
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == "__main__":
    main()