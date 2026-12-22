package com.example.myapplication;

import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.Button;
import android.widget.RadioGroup;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;

import com.google.android.material.chip.Chip;

public class MainActivity2 extends AppCompatActivity implements View.OnClickListener {

    TextView tvHello;
    Button btnSend;
    RadioGroup rgSize;
    Chip[] toppings;

    String name, phone;

    // Prices and names, in the same order as the views
    String[] toppingNames = {"Olives", "Mushrooms", "Corn", "Onion", "Extra cheese", "Pineapple", "Garlic"};
    int[] toppingPrices = {4, 5, 3, 3, 6, 5, 4};
    String[] sizeNames = {"Small", "Medium", "Large"};
    int[] sizePrices = {30, 40, 50};

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main2);

        // Connect all the chips into one array
        toppings = new Chip[]{
                findViewById(R.id.cbOlives), findViewById(R.id.cbMushrooms),
                findViewById(R.id.cbCorn), findViewById(R.id.cbOnion),
                findViewById(R.id.cbCheese), findViewById(R.id.cbPineapple),
                findViewById(R.id.cbGarlic)};

        // Show the price on every chip
        for (int i = 0; i < toppings.length; i++) {
            toppings[i].setText(toppingNames[i] + "  +" + toppingPrices[i] + "₪");
        }

        // Get the details from the first screen
        name = getIntent().getStringExtra("name");
        phone = getIntent().getStringExtra("phone");

        // The first line shows the user name
        tvHello = findViewById(R.id.tvHello);
        tvHello.setText("Hi " + name);

        // Connect the size group and the button
        rgSize = findViewById(R.id.rgSize);
        btnSend = findViewById(R.id.btnSend);
        btnSend.setOnClickListener(this);
    }

    @Override
    public void onClick(View v) {
        if (v.getId() == R.id.btnSend) {
            // Find the chosen size and start the total with its price
            int sizeIndex = 1;
            if (rgSize.getCheckedRadioButtonId() == R.id.rbSmall) {
                sizeIndex = 0;
            } else if (rgSize.getCheckedRadioButtonId() == R.id.rbLarge) {
                sizeIndex = 2;
            }
            int total = sizePrices[sizeIndex];

            // Collect the checked toppings and add their prices
            String chosen = "";
            for (int i = 0; i < toppings.length; i++) {
                if (toppings[i].isChecked()) {
                    chosen += toppingNames[i] + ", ";
                    total += toppingPrices[i];
                }
            }

            // Pass the order to the summary screen
            Intent intent = new Intent(this, MainActivity3.class);
            intent.putExtra("name", name);
            intent.putExtra("phone", phone);
            intent.putExtra("size", sizeNames[sizeIndex]);
            intent.putExtra("toppings", chosen);
            intent.putExtra("total", total);
            startActivity(intent);
        }
    }
}
