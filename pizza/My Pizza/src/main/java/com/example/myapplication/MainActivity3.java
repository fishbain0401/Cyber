package com.example.myapplication;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintWriter;
import java.net.Socket;

public class MainActivity3 extends AppCompatActivity implements View.OnClickListener {

    // 10.0.2.2 is the computer when running on the emulator, change it for a real phone
    static final String SERVER_IP = "192.168.4.101";
    static final int SERVER_PORT = 5555;

    TextView tvHello, tvSummary, tvTotal, tvStatus;
    Button btnUpdate, btnConfirm;

    String name, phone, size, toppings;
    int total;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main3);

        // Get the order from the previous screen
        name = getIntent().getStringExtra("name");
        phone = getIntent().getStringExtra("phone");
        size = getIntent().getStringExtra("size");
        toppings = getIntent().getStringExtra("toppings");
        total = getIntent().getIntExtra("total", 0);

        // Connect the views
        tvHello = findViewById(R.id.tvHello);
        tvSummary = findViewById(R.id.tvSummary);
        tvTotal = findViewById(R.id.tvTotal);
        tvStatus = findViewById(R.id.tvStatus);
        btnUpdate = findViewById(R.id.btnUpdate);
        btnConfirm = findViewById(R.id.btnConfirm);

        // Show the user name, the description and the price
        tvHello.setText("Hi " + name);
        tvSummary.setText("Size: " + size + "\nToppings: " + (toppings.isEmpty() ? "none" : toppings));
        tvTotal.setText("Total: " + total + "₪");

        // Listen to both buttons
        btnUpdate.setOnClickListener(this);
        btnConfirm.setOnClickListener(this);
    }

    @Override
    public void onClick(View v) {
        if (v.getId() == R.id.btnUpdate) {
            // Go back to the previous screen
            finish();
        } else if (v.getId() == R.id.btnConfirm) {
            // Build one line with all the order details and send it
            String order = name + ";" + phone + ";" + size + ";" + toppings + ";" + total;
            tvStatus.setText("Sending your order...");
            btnConfirm.setEnabled(false);
            sendOrder(order);
        }
    }

    private void sendOrder(String order) {
        new Thread(() -> {
            String answer = null;
            try {
                // Connect to the server
                Socket socket = new Socket(SERVER_IP, SERVER_PORT);
                PrintWriter out = new PrintWriter(socket.getOutputStream(), true);
                BufferedReader in = new BufferedReader(new InputStreamReader(socket.getInputStream()));

                // Send the order and wait for the answer
                out.println(order);
                answer = in.readLine();
                socket.close();
            } catch (IOException e) {
                answer = null;
            }

            // Update the screen from the main thread
            final String result = answer;
            runOnUiThread(() -> showResult(result));
        }).start();
    }

    private void showResult(String answer) {
        if (answer != null) {
            // The server answered, so move to the screen that says the order is ready
            Intent intent = new Intent(this, MainActivity4.class);
            intent.putExtra("name", name);
            startActivity(intent);
            finish();
        } else {
            // No answer, let the user try again
            tvStatus.setText("Could not reach the server, try again");
            btnConfirm.setEnabled(true);
        }
    }
}
